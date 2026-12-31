# Ascon-MAC 轉帳驗證與防重放機制的實作與評估

[![Python](https://img.shields.io/badge/Python-3.10%2B-brightgreen)](https://www.python.org/)
[![ascon](https://img.shields.io/badge/ascon-0.0.9-246991)](https://pypi.org/project/ascon/0.0.9/)

高等密碼學期末專題。Alice 匯了 1,000 元給 Bob，因為沒收到回覆，又送出同一筆交易。兩次的訊息鑑別碼（MAC）都正確，接收端應該接受幾次？

本專題比較「只驗證 MAC」與「驗證 MAC 後查詢交易編號」兩種流程，並量測 Ascon-Mac 和 Ascon-Maca 在六種訊息長度下產生標籤的時間。

> ⚠️ 本專題僅模擬交易，沒有實際扣款。20 項測試均符合預期，只能說明已測情境的程式行為，不能作為密碼安全性證明。

- **作者**　陳玉綺
- **報告**　[Ascon-MAC 期末技術報告](docs/Ascon-MAC.pdf)
- **影片**　[Ascon-MAC 期末成果展示（5 分鐘）](https://youtu.be/FCdF7FhhACk?si=UaTmffyNY-JkNYUE)
- **實驗**　[Colab 筆記本](docs/Ascon-MAC.ipynb)　[功能測試](results/tests.csv)　[效能數據](results/summary.csv)

## 1. 研究目的

1. 如果有人修改轉帳金額、收款人或交易編號，原來的標籤還能通過驗證嗎？
2. 如果內容和標籤都沒有改變，接收端如何區分重送和另一筆同額新交易？遺失交易紀錄後會怎樣？
3. 在相同金鑰長度及標籤長度下，兩個 MAC 版本處理短訊息與長訊息的耗時相差多少？

## 2. 參考論文

- **主論文**　C. Dobraunig, M. Eichlseder, F. Mendel, M. Schläffer. *Ascon MAC, PRF, and Short-Input PRF: Lightweight, Fast, and Efficient Pseudorandom Functions*. CT-RSA 2024. [DOI](https://doi.org/10.1007/978-3-031-58868-6_15)／[作者公開版（ePrint 2021/1574）](https://eprint.iacr.org/2021/1574.pdf)。表 2 列出參數，第 2.5 節演算法 2 說明標籤產生與驗證。
- **重放防護**　Backman、Richer 與 Sporny，[*HTTP Message Signatures*，RFC 9421 §7.2.2](https://www.rfc-editor.org/rfc/rfc9421.html#section-7.2.2)。本專題借用唯一識別值的概念，未實作完整 HTTP 簽章協定。
- **程式來源**　[pyascon](https://github.com/meichlseder/pyascon) 的 [ascon 0.0.9](https://pypi.org/project/ascon/0.0.9/)。固定使用支援兩個 MAC 版本的 Python 參考實作，授權見 [CC0 1.0](ascon/LICENSE)。

## 3. 系統架構

發送端將交易內容編碼，再使用共享金鑰產生 16 B 標籤。接收端先重算並比對標籤，驗證成功後才查詢已接受的交易編號。兩端在同一個 Python 程序內模擬。

![模擬轉帳從發送、重算標籤，到查重與接收判定的流程](docs/flow.png)

| 檔案 | 內容 |
| --- | --- |
| [protocol.py](protocol.py) | **核心流程**。建立固定格式的交易訊息，驗證標籤並依交易編號查重。 |
| [scenarios.py](scenarios.py) | 為每個版本建立十種測試情境與預期輸出。 |
| [demo.py](demo.py) | 執行完整示範，輸出功能測試、計時表和 HTML 報告。 |
| [ascon/](ascon/) | 第三方演算法原始碼、授權文件與套件資訊。 |
| [bench/](bench/) | 計時、核對原始數據、重繪圖表及產生報告。 |
| [tests/test_transfers.py](tests/test_transfers.py) | 使用 unittest 對照留存的 20 項判定，檢查重跑結果。 |
| [docs/](docs/) | 十頁技術報告、流程圖與可獨立執行的 Colab 筆記本。 |
| [results/](results/) | 原始實驗檔、效能圖表與整理專案後的驗證紀錄。 |

## 4. 方法與交易驗證流程

**交易輸入**　發送端將下列 JSON 以 UTF-8 編碼成 66 B。交易編號也在 MAC 的保護範圍內。

```json
{"amount_TWD":1000,"id":"T001","recipient":"Bob","sender":"Alice"}
```

**標籤驗證**　發送端以 `ascon.mac()` 計算標籤，接收端用同一把金鑰及收到的訊息重算，再由 `hmac.compare_digest()` 比對。每個版本各使用一把隨機 16 B 金鑰，程式不將金鑰寫入結果檔。

| 接收端設定 | 第一次收到 T001 | 再次收到原樣的 T001 | 原因 |
| --- | --- | --- | --- |
| 只驗 MAC，`seen=None` | 接受 | 接受 | 標籤正確，沒有查詢交易歷史。 |
| 驗 MAC 並保留 `seen` | 接受並記錄 | 拒絕重複交易 | 集合內已有 T001。 |
| 第二次改用空集合 | 接受並記錄 | 接受 | 先前的 T001 紀錄已消失。 |

**比較組設定**　套件的兩個版本都產生 128 位元標籤，輸入區塊與中間置換輪數不同。

| 參數 | Ascon-Mac | Ascon-Maca |
| --- | ---: | ---: |
| 金鑰／標籤長度 | 16 B／16 B | 16 B／16 B |
| 每個輸入區塊 | 32 B | 40 B |
| 中間區塊置換輪數 | 12 | 8 |
| 初始化及最後區塊置換輪數 | 各 12 | 各 12 |

### 與論文的差異（誠實揭露）

- 原論文提出 PRF、短輸入 PRF 與 MAC。本專題使用公開套件驗證其中的 MAC 功能，未完整重現論文的所有設計與平台實驗。
- 原論文表 2 列出 Ascon-MAC。Ascon-Maca 是本專題另外選取的套件比較組。交易編號與查重紀錄屬於應用層延伸。
- 論文表 5 使用每位元組所需的處理器週期數。本專題量測 Python 每次呼叫的微秒數，兩者無法直接比較。

## 5. 安裝與執行

**本機執行**　使用 Python 3.10 以上版本。下載並解壓縮整個專案，在含有 `demo.py` 的資料夾開啟終端機。已附 `ascon/`，基本示範可以離線執行，不需額外資料集。

```bash
python demo.py
python demo.py --amount 2500
```

Windows 若使用 Python Launcher，可將 `python` 換成 `py`。預設金額為 1,000 元。第二行示範修改金額，可單獨執行。成功時會看到以下訊息。

```text
20/20 checks passed. Open runs/latest/report.html
```

用瀏覽器開啟 `runs/latest/report.html` 查看新結果。再次執行會更新 `runs/latest/`，保留原始的 [results/](results/)。

**Google Colab**　下載 [Ascon-MAC.ipynb](docs/Ascon-MAC.ipynb)，在 [Colab](https://colab.research.google.com/) 上傳筆記本並依序執行。第一個程式區塊會安裝 `ascon==0.0.9`，最後一格可下載新結果。

**套件需求**　單獨安裝 ascon 時可使用 [requirements.txt](requirements.txt)。[requirements-bench.txt](requirements-bench.txt) 僅用於重繪圖表。

## 6. 測試與驗證

在專案根目錄執行以下指令。前兩行可直接核對專案，後三行用於重新量測與繪圖。

```bash
python -m unittest discover -s tests -v
python -m bench.verify_results
python -m bench.run_bench
python -m pip install -r requirements-bench.txt
python -m bench.plot_results
```

| 指令或測試 | 檢查內容 | 預期結果 |
| --- | --- | --- |
| `unittest` | 兩版本各十種情境，對照 tests.csv | `Ran 20 tests`，最後顯示 `OK` |
| `bench.verify_results` | 20 筆判定、84 筆計時、每輪呼叫次數和 12 組中位數 | 六列耗時與降幅，最後顯示 `OK` |
| `bench.run_bench` | 只重跑效能量測 | 產生 `runs/benchmark/raw.csv` 與 `summary.csv` |
| `bench.plot_results` | 預設讀取提交的原始數據，重繪英文座標軸的圖 | 在 `runs/figures/` 產生兩張 PNG |

若要改核對完整示範的新結果，可執行 `python -m bench.verify_results runs/latest`。重繪該次的圖表可執行 `python -m bench.plot_results runs/latest`。

[單元測試紀錄](results/test_log.txt)　[示範輸出](results/demo_log.txt)　[原始數據核對紀錄](results/verification.txt)

## 7. 實驗結果

**環境**　Linux、Python 3.13.18、ascon 0.0.9。詳見 [env.txt](results/env.txt)。以下數據來自本人執行後匯出的結果。下載 [report.html](results/report.html) 後可用瀏覽器離線開啟。

**7.1 轉帳驗證**　每列分別測試兩個版本，合計 20 項均符合預期。[原始測試表](results/tests.csv)

| 測試情境 | Ascon-Mac | Ascon-Maca |
| --- | --- | --- |
| 金額改成 10,000 元，保留原標籤 | 驗證失敗 | 驗證失敗 |
| 收款人改成 Carol | 驗證失敗 | 驗證失敗 |
| 更改交易編號，沿用原標籤 | 驗證失敗 | 驗證失敗 |
| 接收端使用錯誤金鑰 | 驗證失敗 | 驗證失敗 |
| 只驗 MAC，首次送達 | 接受 | 接受 |
| 只驗 MAC，原樣重送 | **接受** | **接受** |
| 驗 MAC 並查編號，首次送達 | 接受 | 接受 |
| 驗 MAC 並查編號，原樣重送 | **拒絕重複交易** | **拒絕重複交易** |
| 同額新交易 T002，使用新標籤 | 接受 | 接受 |
| 清空編號紀錄後重送 T001 | **接受** | **接受** |

**7.2 產生一次標籤的耗時**　[逐輪紀錄](results/raw.csv)／[中位數彙整](results/summary.csv)

每組測七輪，兩版本交替先後。每輪暖身兩次，再取該輪總時間除以執行次數。下表列出七個輪平均值的中位數。耗時降幅以原始數據計算，公式為 `(Mac − Maca) / Mac × 100%`。

| 訊息長度 | 每輪次數 | Ascon-Mac（μs） | Ascon-Maca（μs） | 耗時降幅 |
| ---: | ---: | ---: | ---: | ---: |
| 16 B | 30 | 269.90 | 244.22 | 9.52% |
| 32 B | 30 | 369.70 | 253.75 | 31.36% |
| 40 B | 30 | 357.30 | 305.88 | 14.39% |
| 64 B | 20 | 455.73 | 313.66 | 31.17% |
| 256 B | 10 | 972.18 | 637.41 | 34.43% |
| 1,024 B | 5 | 3,090.33 | 1,818.71 | **41.15%** |

![兩版本在六種訊息長度下的 MAC 產生時間，越短越快](results/fig_cost.png)

**7.3 逐輪變化**　左圖為 16 B，右圖為 1,024 B。兩圖縱軸尺度不同，請在同一張圖內比較。

![兩個版本在短訊息與長訊息下的七輪耗時](results/fig_rounds.png)

**觀察**

1. **同額不等於重複。** T001 再次送達時，保留紀錄的接收端會拒絕。若改成 T002 並重算標籤，即使金額一樣，接收端仍會接受。
2. **訊息長度會影響差距。** 在 32 B 時，Ascon-Mac 加入填充後需要兩個區塊，Ascon-Maca 只需一個。到了 40 B，兩者都需要兩個區塊。這可部分解釋降幅從 31.36% 縮小至 14.39% 的現象。
3. **中位數較低，單輪仍可能較慢。** 六種長度共 42 組同輪比較，Ascon-Maca 有 41 組耗時較低。16 B 第五輪則比 Ascon-Mac 多用約 1.37 μs。
4. **保留波動。** 1,024 B 第七輪的 Ascon-Maca 耗時達 3,216.23 μs。保留該輪後，七輪平均值為 2,031.07 μs，中位數為 1,818.71 μs。沒有當時的 CPU 負載紀錄，無法判定成因。

## 8. 安全分析摘要

假設共享金鑰未外洩，第三方可能修改或重送已傳送的訊息。以下判定針對本次實驗。

| 性質 | 只驗 MAC | 驗 MAC 並保存交易編號 |
| --- | --- | --- |
| 偵測測試中的欄位修改 | 可以 | 可以 |
| 辨識已接受的交易再次送達 | 無法辨識 | 紀錄存在時可辨識 |
| 紀錄遺失後仍辨識舊交易 | 無法辨識 | 無法辨識 |
| 隱藏金額與收款人 | 未提供 | 未提供 |
| 允許同額、不同編號且標籤正確的新交易 | 可以 | 可以 |

接收端先驗證標籤才登記編號，因此驗證失敗的資料不會占用編號。兩端都持有同一把金鑰，僅憑標籤無法向第三方證明是誰產生交易。

## 9. 限制

- 使用單一付款人、單一程序與記憶體集合，尚未驗證多台伺服器、同時送達、程序重啟與紀錄過期。
- 計時輸入為重複的 `x` 字元，只測量標籤產生時間。交易編碼、查重、資料庫寫入和網路傳輸都不在計時範圍內。
- 發送與驗證共用同一套件。功能測試無法取代獨立測試向量、其他實作的互通性驗證或形式化安全證明。
- 後續可以把付款人與交易編號組成唯一鍵，將交易與編號寫入同一筆資料庫交易，再測試重啟和並行請求。

## 10. 本人貢獻與 AI 使用聲明

- **本人工作**　選定研究題目，在 Colab 執行模擬轉帳與效能實驗，匯出本專題使用的 `tests.csv`、`raw.csv`、`summary.csv` 及 `report.html`。
- **第三方實作**　MAC 演算法使用 ascon 0.0.9。交易編號查重是本專題加入的應用設計，沒有修改 Ascon 的核心置換。
- **AI 協助**　ChatGPT 協助整理文獻、撰寫程式、設計測試、分析資料、繪圖、編寫報告與 README，以及整理專案後重跑測試。測試與示範日誌來自整理後的驗證，原始效能數據保留自本人實驗。
