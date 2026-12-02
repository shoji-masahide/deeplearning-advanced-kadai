"""VGG16モデルを用意する。ローカルでもHerokuビルド時でも使用する。"""
import os
import shutil
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MODELS = ROOT / 'prediction' / 'models'
MODEL_PATH = MODELS / 'vgg16.h5'
LABEL_DIR = MODELS / 'keras_cache' / 'models'
MODELS.mkdir(parents=True, exist_ok=True)
LABEL_DIR.mkdir(parents=True, exist_ok=True)

# ダウンロードした重みと保存後のモデルが二重に残らないようにする。
# KerasのキャッシュはTensorFlowのimport前に設定する。
with tempfile.TemporaryDirectory() as cache:
    os.environ['KERAS_HOME'] = cache
    os.environ.setdefault('CUDA_VISIBLE_DEVICES', '-1')
    os.environ.setdefault('TF_CPP_MIN_LOG_LEVEL', '2')
    import numpy as np
    from tensorflow.keras.applications.vgg16 import VGG16, decode_predictions

    if not MODEL_PATH.is_file():
        # ImageNetで学習済みの重みを公式配布元から取得する。
        # include_top=True：1000カテゴリを分類する出力層を含める。
        model = VGG16(weights='imagenet', include_top=True)
        # 教材と同じh5形式でモデルを保存する（学習はしない）。
        temporary_model = MODELS / 'vgg16.building.h5'
        model.save(str(temporary_model), include_optimizer=False)
        temporary_model.replace(MODEL_PATH)
    else:
        print('既存のvgg16.h5を使用します。')

    # decode_predictionsが利用するカテゴリ名辞書も事前に取得。
    # ダミー配列をデコードするだけであり、モデルの推論ではない。
    decode_predictions(np.zeros((1, 1000), dtype=np.float32), top=5)
    shutil.copy2(Path(cache) / 'models' / 'imagenet_class_index.json', LABEL_DIR)
    # withブロック終了時にダウンロードした元の重みを削除。
print(f'Model ready: {MODEL_PATH} ({MODEL_PATH.stat().st_size / 1024**2:.1f} MiB)')
