"""VGG16による画像判定。HerokuではTensorFlowを使わずLiteRTで推論する。"""
import base64
import json
import logging
import time
from functools import lru_cache
from io import BytesIO
from threading import Lock

from django.conf import settings
from django.shortcuts import render
from django.views.decorators.http import require_http_methods
from .forms import ImageUploadForm

logger = logging.getLogger(__name__)
_inference_lock = Lock()


@lru_cache(maxsize=1)
def get_model():
    # 量子化済みのVGG16を1ワーカーにつき1回読み込む。
    from ai_edge_litert.interpreter import Interpreter
    if not settings.MODEL_PATH.is_file():
        raise FileNotFoundError('convert_model.py を実行してください。')
    interpreter = Interpreter(model_path=str(settings.MODEL_PATH), num_threads=1)
    interpreter.allocate_tensors()
    inputs = interpreter.get_input_details()[0]
    outputs = interpreter.get_output_details()[0]
    if tuple(inputs['shape']) != (1, 224, 224, 3) or tuple(outputs['shape']) != (1, 1000):
        raise ValueError('VGG16の入出力shapeが一致しません。')
    if str(inputs['dtype'].__name__) != 'float32' or str(outputs['dtype'].__name__) != 'float32':
        raise ValueError('float32入出力のモデルが必要です。')
    logger.info('VGG16 LiteRT model loaded')
    return interpreter, inputs['index'], outputs['index']


@lru_cache(maxsize=1)
def get_labels():
    # 元のKerasと同じImageNetカテゴリ辞書を使用する。
    with settings.LABEL_PATH.open(encoding='utf-8') as f:
        return json.load(f)


def infer(image):
    import numpy as np
    # Keras VGG16のpreprocess_inputと同じ処理：RGB→BGR、平均値を引く。
    x = np.asarray(image, dtype=np.float32)[..., ::-1].copy()
    x -= np.array([103.939, 116.779, 123.68], dtype=np.float32)
    x = x.reshape(1, 224, 224, 3)
    with _inference_lock:
        interpreter, input_idx, output_idx = get_model()
        interpreter.set_tensor(input_idx, x)
        interpreter.invoke()
        scores = interpreter.get_tensor(output_idx)[0]
    # 1000個の予測値から上位5件を取り出す（decode_predictions相当）。
    labels = get_labels()
    indices = np.argsort(scores)[-5:][::-1]
    return [(labels[str(int(i))][0], labels[str(int(i))][1], float(scores[i])) for i in indices]


def classify(img_file):
    from PIL import Image
    img_file.seek(0)
    with Image.open(img_file) as source:
        # Keras load_imgの既定のリサイズ方式(nearest)を維持する。
        image = source.convert('RGB').resize((224, 224), Image.Resampling.NEAREST)
    prediction = infer(image)
    buffer = BytesIO()
    image.save(buffer, format='JPEG', quality=85)
    img_data = 'data:image/jpeg;base64,' + base64.b64encode(buffer.getvalue()).decode('ascii')
    return prediction, img_data


def warmup():
    """必要な場合のみ手動で実行する。起動時には実行しない。"""
    from PIL import Image
    start = time.perf_counter()
    infer(Image.new('RGB', (224, 224)))
    logger.info('VGG16 LiteRT warmup completed in %.2f s', time.perf_counter() - start)


@require_http_methods(['GET', 'POST', 'HEAD'])
def predict(request):
    # GET：空のフォームを返す。POST：画像を検証して推論する。
    if request.method != 'POST':
        return render(request, 'home.html', {'form': ImageUploadForm()})

    form = ImageUploadForm(request.POST, request.FILES)
    if not form.is_valid():
        # 入力エラーはフォームに表示し、推論を行わない。
        return render(request, 'home.html', {'form': form}, status=400)

    start = time.perf_counter()
    try:
        prediction, img_data = classify(form.cleaned_data['image'])
    except Exception:
        # 詳細はサーバーのログへ。秘密情報や例外の内容は画面に出さない。
        logger.exception('Image classification failed')
        form.add_error(None, '画像判定に失敗しました。別の画像でお試しください。')
        return render(request, 'home.html', {'form': form}, status=500)

    logger.info('Image classification: %.2f s', time.perf_counter() - start)
    # 8. テンプレートに判定結果と画像を渡す。
    return render(request, 'home.html', {
        'form': form, 'prediction': prediction, 'img_data': img_data,
    })
