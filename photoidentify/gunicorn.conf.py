"""512MBのDynoを想定してワーカーを1つに制限する。"""
import os
bind = '0.0.0.0:' + os.getenv('PORT', '8000')
workers = 1
threads = 1
worker_class = 'sync'
timeout = 60
accesslog = '-'
errorlog = '-'
# 起動時のウォームアップは行わない。初回判定時に読み込む。
