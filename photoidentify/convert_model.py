"""ローカルの学習済みVGG16を推論用に変換する。再学習は行わない。"""
import os
from pathlib import Path

os.environ.setdefault('CUDA_VISIBLE_DEVICES', '-1')
os.environ.setdefault('TF_NUM_INTRAOP_THREADS', '2')
os.environ.setdefault('TF_NUM_INTEROP_THREADS', '1')
ROOT = Path(__file__).resolve().parent / 'prediction' / 'models'
SOURCE = ROOT / 'vgg16.h5'
TARGET = ROOT / 'vgg16_int8.tflite'
LABELS = ROOT / 'keras_cache' / 'models' / 'imagenet_class_index.json'


def main():
    if not SOURCE.is_file() or not LABELS.is_file():
        raise FileNotFoundError('既存のvgg16.h5とimagenet_class_index.jsonが必要です。')
    import tensorflow as tf
    print('Loading existing VGG16...', flush=True)
    model = tf.keras.models.load_model(str(SOURCE), compile=False)
    if tuple(model.input_shape[1:]) != (224, 224, 3) or model.output_shape[-1] != 1000:
        raise ValueError('VGG16の入出力shapeが一致しません。')
    # バッチサイズ1で推論用のグラフを作る。推論や学習は行わない。
    print('Converting (dynamic range quantization)...', flush=True)
    converter = tf.lite.TFLiteConverter.from_keras_model(model)
    converter.optimizations = [tf.lite.Optimize.DEFAULT]
    # LiteRT組み込み演算のみを使う。TensorFlow本体を本番に要求しない。
    converter.target_spec.supported_ops = [tf.lite.OpsSet.TFLITE_BUILTINS]
    data = converter.convert()
    tmp = TARGET.with_suffix('.tmp')
    tmp.write_bytes(data)
    tmp.replace(TARGET)
    print(f'Model ready: {TARGET} ({TARGET.stat().st_size / 1024**2:.1f} MiB)', flush=True)


if __name__ == '__main__':
    main()
