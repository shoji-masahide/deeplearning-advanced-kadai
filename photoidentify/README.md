# Djangoで画像判定アプリを作ろう｜修了課題・Heroku公開版

修了課題のVGG16（ImageNet 1000カテゴリ、上位5件）をそのまま使い、解説コメント付きの完成プロジェクトにしたものです。
教材のWeb画面・画像プレビュー・上位5件の表は維持します。7章のHeroku公開手順を修了課題用に拡張します。
2026-11-29時点の構成候補。実際のTensorFlow推論とHerokuデプロイは未検証です。

## 1. 開発環境とモデルの準備

ZIPを解凍し、manage.py のある `photoidentify/` に移動します。WSL2 Ubuntu/Linux x86-64を推奨します。
Python 3.12が必要です。Windows x86-64ネイティブでもローカル開発サーバーは利用できますが、GunicornはUnix向けです。
Apple Siliconなどは別のTensorFlowパッケージが必要な場合があります。

```bash
cd photoidentify
python3.12 -m venv .venv
source .venv/bin/activate
python --version
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
export DJANGO_DEBUG=True
python prepare_model.py
```

Windows PowerShellでは `py -3.12 -m venv .venv`、`.\.venv\Scripts\Activate.ps1`、`$env:DJANGO_DEBUG='True'` に読み替えます。
`prepare_model.py` は約528MBの公式VGG16モデルの重みを取得し、`prediction/models/vgg16.h5` とカテゴリ名辞書を生成します。既に正しいvgg16.h5を持っている場合は配置してから実行できます。
`dummy_vgg16.h5` は推論用ではありません。空ファイルをvgg16.h5として使わないでください。

```bash
python manage.py check
python manage.py test
python manage.py shell -c "from prediction.views import warmup; warmup()"
python manage.py runserver --noreload
```

http://127.0.0.1:8000/ を開き、JPEG/PNGを送信。5件の判定結果が返ることを確認します。warmupのコマンドは別プロセスなので開発サーバーのモデルキャッシュには引き継がれません。
Windowsでも `runserver` を使用してください。Django側テストは推論をモック化しています。

## 2. 講師の説明順序

| ファイル | 説明する処理 |
|---|---|
| `photoidentify/urls.py` | URLとViewの対応 |
| `prediction/forms.py` | ImageFieldで画像を受け取り、形式・容量を検証 |
| `prediction/views.py` | GET・POST、画像前処理、VGG16推論、上位5件、結果の受け渡し |
| `prediction/templates/home.html` | 入力フォーム、CSRF、プレビュー、表形式の結果表示 |
| `prepare_model.py` | ImageNet学習済みモデルを用意（学習しない） |
| `photoidentify/settings.py` | DEBUG、SECRET_KEY、ALLOWED_HOSTS、HTTPS、アップロード制限 |
| `prediction/middleware.py` | 大きなPOSTをフォーム解析より前に拒否 |
| `.python-version` / `requirements.txt` | Heroku上の実行環境 |
| `bin/post_compile` | ビルド時にモデルを取得 |
| `Procfile` / `gunicorn.conf.py` | 本番用サーバー起動、1ワーカー、モデルの事前読み込み |

### 画像判定処理の流れ

画像ファイル → 224×224 RGB → (1,224,224,3) → preprocess_input() → model.predict() → (1,1000) → decode_predictions(top=5)[0] → HTMLの表。
`get_model()` の lru_cache はプロセス内キャッシュです。HerokuではGunicornのワーカー起動時にwarmupを行い、最初のユーザーリクエストでモデルをダウンロードしない設計にします。
プレビューはブラウザだけで動作。表示する画像はサーバーで実際に推論に使った224×224画像から生成するためhiddenフィールドは使いません。

## 3. Herokuの公開準備（Cedar Classic Buildpack / Common Runtime）

Herokuアカウント、支払い方法、Heroku CLI、Gitを準備してください。Gitリポジトリのルートはmanage.pyと同じ階層です。
VGG16は約528MB。Eco/Basic/Standard-1Xは512MB相当のRAMなので適切とは言えません。Standard-2X (1GB) も不足する可能性が高く、VGG16を維持する短時間の実習ではPerformance-M (2.5GB) を初期候補にします。動作保証ではありません。
Performance-Mは公表価格約$0.34/時、月最大$250。**料金の発生を了解してから実行**し、授業後には必ず停止します。

```bash
git init
git add .
git update-index --chmod=+x bin/post_compile
git status
git commit -m "Implement VGG16 classification app for Heroku"
git branch -M main
heroku login
heroku create --stack heroku-24
heroku buildpacks:set heroku/python
heroku info
```

`heroku info` の Web URL から `https://` と末尾の `/` を除いたホスト名を確認します。
`.gitignore` により巨大なモデル、仮想環境、カテゴリ辞書はGitへ含めません。`git ls-files` でも確認してください。
既存Git履歴に巨大ファイルが入っている場合は、この新規プロジェクトで別リポジトリにするか履歴の整理が必要です。

```bash
heroku config:set DJANGO_SECRET_KEY="$(python -c 'from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())')"
heroku config:set DJANGO_DEBUG=False
heroku config:set DJANGO_ALLOWED_HOSTS="実際のHerokuのホスト名"
heroku config:set DISABLE_COLLECTSTATIC=1
git push heroku main
```

PowerShellで秘密鍵を設定する場合は `$key = python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"` に続けて `heroku config:set "DJANGO_SECRET_KEY=$key"` を実行します。秘密鍵はGitにコミットしないでください。
`bin/post_compile` が依存関係のインストール後にモデルを取得し、slugに含めます。ビルドログで `Model ready:` と `Compressing` 後のサイズを確認します。
2026年3月以降、Classic Buildpackの既定slug上限は圧縮後1000MB。モデルとTensorFlowの組み合わせが上限に収まるかは実ビルドで確認します。
失敗したらモデルの二重格納を確認し、上限引き上げ申請または別方式（Docker/Container Registry等）を検討します。上限回避のために毎リクエストでモデルをダウンロードしないでください。

## 4. Dynoを起動して確認

初回デプロイで小さいDynoが自動起動するとメモリ不足で落ちる場合があります。料金確認後、次のコマンドでサイズ・台数を明示します。

```bash
heroku ps:scale web=1:performance-m
heroku ps
heroku logs --tail
```

ログに `VGG16 is ready` が出てから、別ターミナルで実行します。

```bash
heroku open
```

確認内容：公開HTTPS URL、画像選択とプレビュー、上位5カテゴリ、異なる画像の推論、画像形式・サイズエラー、連続判定、ログの推論時間・メモリ。
`gunicorn.conf.py` の60秒はワーカー起動を含むタイムアウトであり、Herokuルーターの30秒制限を延ばすものではありません。推論が30秒を超える場合、CPU・メモリ・非同期化・モデル選択の見直しが必要です。
初回準備が長くてワーカーが再起動する場合もログで確認してください。

### エラー確認

| ログ | 調べること |
|---|---|
| Slug size too large | モデルと重みの二重格納、依存関係、上限 |
| R14/R15 | Dynoのメモリ消費・サイズ、ワーカー数 |
| H12 | 30秒以内にHTTP応答できない |
| H10 | 起動失敗、環境変数、モデルファイル、メモリ |
| 400 DisallowedHost | DJANGO_ALLOWED_HOSTSのホスト名 |
| 403 CSRF | HTTPS・Cookie・CSRFトークン、ホスト名 |
| FileNotFoundError | bin/post_compileが実行されたか、モデル配置 |

## 5. 実習終了後の停止

```bash
heroku ps:scale web=0
heroku ps
```

実習用の公開デモです。常時公開する本番サービスでは認証、レート制限、モニタリング、実測に基づく容量設定、依存関係の固定と更新、アップロード制限のインフラ側での実施が別途必要です。
スケール0にしても別途有料アドオン等があれば費用が発生する可能性があります。不要なアプリ・アドオンはHeroku Dashboardで確認してください。

## 参考（公式）

- https://keras.io/api/applications/ （VGG16の容量）
- https://keras.io/api/applications/vgg/vgg_preprocessing/ （前処理とデコード）
- https://devcenter.heroku.com/articles/python-support （Pythonバージョン）
- https://devcenter.heroku.com/articles/slug-compiler （slug上限）
- https://devcenter.heroku.com/articles/dyno-sizes （Dynoサイズ・価格）
- https://devcenter.heroku.com/articles/usage-and-billing （時間単位の料金）
- https://devcenter.heroku.com/articles/request-timeout （HTTPタイムアウト）
- https://github.com/heroku/heroku-buildpack-python/blob/main/bin/compile （post_compileフック）
- https://docs.djangoproject.com/en/5.2/howto/deployment/checklist/ （Django公開設定）
