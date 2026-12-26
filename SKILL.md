---
name: anime-character-in-code
description: 用程式碼做動漫/賽璐璐風 3D 角色：量測設計圖、數字表建模、無頭渲染比對迴圈、toon shading、描邊、動漫臉與眼睛、頭髮、衣服、骨架、布料擺動、走路。適用 three.js、Unity、Godot、Unreal、Blender 腳本、Clay。用於「做動漫角色」「把這張圖變模型」「賽璐璐著色」「眼睛閃光」「頭髮高光」「側臉不對」。
---

# 用程式碼做動漫角色（Tsai 版）

改編自 andrewtdiz/anime-pilot 的 anime-character-in-code 技能（MIT，https://github.com/andrewtdiz/anime-pilot）。references/ 五篇保留英文原文，scripts/compare.py 原樣保留（只用 Pillow，純本機、無連網）。

## 方法一句話
量測設計圖，把量測寫成數字表，每個部位都用數字算出來，無頭渲染，把渲染疊在設計圖上比對，改錯的那個數字。

每一步都能驗證。憑印象判斷「看起來很像」會一直失敗，疊圖比對不會。這就是目標驅動法：量化目標（輪廓相似度）加比對迴圈，達標才停。

## 先讀哪篇
| 檔案 | 用途 |
|---|---|
| references/iterate.md | 取得參考圖、量測、各引擎無頭渲染、調整迴圈。先讀這篇 |
| references/shading.md | 兩階光、陰影色、描邊、rim light、頭髮色帶，附 shader 程式 |
| references/face.md | 臉部比例、shader 畫眼睛、閃光、眨眼、側臉為什麼要變形 |
| references/body.md | 身體、手、頭髮、衣服、骨骼權重、走路、頭髮布料擺動 |
| references/clay.md | 只有用 Clay Engine 時讀（可選） |

## 比對工具
scripts/compare.py 量測設計圖、疊圖比對，需要 Python 加 Pillow：
- `python compare.py measure REF --height 1.70` 量各高度寬度，產出第一張數字表
- `python compare.py overlay REF RENDER out.png` 疊圖，算輪廓吻合度，差異處上色
- `python compare.py sheet out.png ...` 做標籤對照圖

## 順序
每一步都量測自前一步。後段的修改便宜，前段的貴：
1. 參考圖：正、側、背三視圖
2. 量測成數字表
3. 身體與頭
4. 臉與眼睛
5. 頭髮、衣服
6. 骨架、權重
7. 動作、擺動物理
每步渲染疊圖比對，相似度達標（例如 98%）才進下一步；連續三輪沒進步就停下來回報卡在哪。

## 規則
- 數字由工具算、文字由 AI 寫：相似度用 compare.py 算，不憑感覺報
- 角色本體範例在原 repo（Clay Engine，253,000 三角形），要跑本體需另裝 Clay；技能本身不限引擎
- 與 3d-game-dev 互補：那支是概念詞彙，這支是角色製作流程
