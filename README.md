# anime-character-in-code（繁體中文改良版）

用程式碼做動漫 / 賽璐璐風 3D 角色的 agent skill：量測設計圖、數字表建模、無頭渲染疊圖比對、量化相似度達標才停。

改編自 [andrewtdiz/anime-pilot](https://github.com/andrewtdiz/anime-pilot) 的 anime-character-in-code 技能（MIT）。SKILL.md 改寫為台灣繁體中文並對齊目標驅動法（驗收標準、停止條件、卡住出口）；references/ 五篇保留英文原文；scripts/compare.py 原樣保留（只用 Pillow，純本機、無連網）。

## 方法一句話
量測設計圖，把量測寫成數字表，每個部位都用數字算出來，無頭渲染，把渲染疊在設計圖上比對，改錯的那個數字。

## 使用
把這個資料夾放進你的 agent skills 目錄，給它一張角色設計圖（三視圖最佳），它會依 SKILL.md 的順序執行：參考圖 → 量測 → 身體與頭 → 臉與眼睛 → 頭髮衣服 → 骨架 → 動作，每步用 compare.py 算輪廓相似度。

適用 three.js、Unity、Godot、Unreal、Blender 腳本、Clay Engine。

## 授權
MIT。原始技能與 compare.py 版權屬 andrewtdiz，見原 repo。
