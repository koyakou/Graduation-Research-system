開発者用（ゲーム実行には不要）。Node.js: node extract.cjs で埋込スクリプトを展開し、node numbered-client.cjs、node network-test.cjs、node rules-test.cjs。Python + Playwright + Chromium: browser.py（模擬一連実験）、admin-multi.py（模擬12件集計）、direct-browser.py（直接起動、環境制限あり）。旧版のcalibrate/verify/physical/national-drive/raw-browserは交通モデル再検証用。旧版検証結果はRELEASE_NETWORK_REPORT.json等に記録。今回全27条件・全87系統を再走行したわけではない。
RC2追加：preflight.py（確認ページ・模擬保存・実際のJSONダウンロード）、storage-failure-browser.py（開始・アンケート保存エラー注入）。file://直接起動は管理者ポリシーでブロック。

RC3追加：layout-browser.py（実際の基準・施策計算、1920×1080/1366×768/1280×720/1024×600で表示領域を測定）。rc3-model.cjs 4（300秒の再現性・時間帯・増便等）、rc3-model.cjs 5（TIME_FACTOR/COST_FACTORを0.8または1.2に設定して感度分析）。verify.cjs 3（別シード300秒・別時刻60秒）。検証用の重み変更は配布HTMLに反映しない。
