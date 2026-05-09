import json
import time
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException

# === 1. 設定 Chrome Driver ===
# 將此處路徑換成您自己的 chromedriver.exe 路徑
service = Service(r"C:\Users\lzh08\OneDrive\桌面\爬蟲\chromedriver-win64\chromedriver.exe")
options = Options()
options.add_argument("--start-maximized")
# options.add_argument("--headless")  # 如果不想看到瀏覽器畫面，可以啟用無頭模式
driver = webdriver.Chrome(service=service, options=options)

# 目標網址
url = r"https://www.google.com/maps/place/%E8%A8%B1%E4%B8%96%E8%B3%93%E5%A9%A6%E7%94%A2%E7%A7%91%E8%A8%BA%E6%89%80/@25.0265044,121.5128467,15z/data=!3m1!5s0x3442a98685b09499:0x19451b9e631d3666!4m10!1m2!2m1!1z6Kix5LiW6LOT5amm55Si56eR6Ki65omA!3m6!1s0x3442a9868f6f0767:0x3b1e6966d5e8f0f0!8m2!3d25.0265044!4d121.5319011!15sChjoqLHkuJbos5PlqabnlKLnp5HoqLrmiYCSAQxneW5lY29sb2dpc3TgAQA!16s%2Fg%2F1tqpwytz?entry=ttu&g_ep=EgoyMDI1MTAyNy4wIKXMDSoASAFQAw%3D%3D"
driver.get(url)

# 設定一個通用的等待器，最多等 15 秒
wait = WebDriverWait(driver, 15)

try:
    print("正在等待網頁載入...")
    # === 2. 點擊「評論」按鈕 ===
    reviews_button_xpath = "//button[contains(@aria-label, '對「許世賓婦產科診所」的評論')]"
    button = wait.until(EC.element_to_be_clickable((By.XPATH, reviews_button_xpath)))
    button.click()
    print("✅ 已點擊「評論」分頁")

    # === 3. 滾動評論區，直到載入所有評論 ===
    scrollable_div_selector = "div.m6QErb.DxyBCb.kA9KIf.dS8AEf.XiKgde"
    scrollable_div = wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, scrollable_div_selector)))
    
    print("🔽 開始滾動評論...")
    
    # 【*** 升級點 1: 延長等待時間 ***】
    # 將等待時間從 8 秒延長到 15 秒，給予更充裕的載入時間
    scroll_wait = WebDriverWait(driver, 15)
    
    # 判斷評論區塊的 CSS Selector
    review_block_selector = "div.jftiEf.fontBodyMedium"
    
    # 【*** 升級點 2: 增加逾時重試機制 ***】
    consecutive_timeouts = 0 # 連續逾時的計數器
    max_timeouts = 3         # 允許的最大連續逾時次數

    while True:
        # 滾動前，先取得當前的評論數量
        last_count = len(driver.find_elements(By.CSS_SELECTOR, review_block_selector))
        
        # 執行滾動
        driver.execute_script("arguments[0].scrollTop = arguments[0].scrollHeight", scrollable_div)

        try:
            # 等待直到評論的數量增加
            scroll_wait.until(
                lambda d: len(d.find_elements(By.CSS_SELECTOR, review_block_selector)) > last_count
            )
            
            # 成功載入新評論
            current_count = len(driver.find_elements(By.CSS_SELECTOR, review_block_selector))
            print(f"載入中... 目前共 {current_count} 筆評論")
            consecutive_timeouts = 0 # 成功載入，重設逾時計數器

            # 【*** 新增功能: 超過 1000 筆自動停止 ***】
            if current_count > 1000:
                print(f"✅ 已抓取超過 1000 筆評論 (目前 {current_count} 筆)，自動停止滾動。")
                break

        except TimeoutException:
            # 發生逾時
            consecutive_timeouts += 1
            print(f"⚠️ 等待逾時 (第 {consecutive_timeouts}/{max_timeouts} 次)... 可能是載入緩慢。")
            
            # 只有在「連續」逾時達到 3 次時才真正停止
            if consecutive_timeouts >= max_timeouts:
                print(f"✅ 連續 {max_timeouts} 次等待逾時，判斷為滾動到底部，評論載入完畢。")
                break
            else:
                # 尚未達到最大次數，繼續嘗試下一次滾動
                continue

    # === 4. 點擊所有「顯示更多」按鈕展開全文 ===
    more_buttons = driver.find_elements(By.XPATH, "//button[contains(@aria-label, '顯示更多')]")
    if more_buttons:
        print(f"🔎 找到 {len(more_buttons)} 個「顯示更多」按鈕，正在展開全文...")
        for button in more_buttons:
            try:
                driver.execute_script("arguments[0].click();", button)
                time.sleep(0.2) 
            except Exception as e:
                print(f"點擊「顯示更多」按鈕時發生錯誤: {e}")
    else:
        print("ℹ️ 沒有找到需要展開的「顯示更多」按鈕。")

    # === 5. 抓出所有評論資料 ===
    time.sleep(1)
    
    review_blocks = driver.find_elements(By.CSS_SELECTOR, review_block_selector)
    print(f"總共抓到 {len(review_blocks)} 筆評論")

    review_data = []
    for block in review_blocks:
        try:
            author_name = block.find_element(By.CSS_SELECTOR, "div.d4r55").text
            comment_text = block.find_element(By.CSS_SELECTOR, "span.wiI7pd").text
            
            review_data.append({
                "author": author_name,
                "comment": comment_text.replace('\n', ' ')
            })
        except Exception:
            continue

    # === 6. 儲存成 JSON 檔案 ===
    output_path = r"C:\Users\lzh08\OneDrive\桌面\爬蟲\評論\許世賓婦產科診所.json"
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(review_data, f, ensure_ascii=False, indent=4)

    print(f"🎉 成功儲存 {len(review_data)} 筆評論至 {output_path}")

except Exception as e:
    print(f"程式執行時發生未預期的錯誤: {e}")

finally:
    # === 7. 關閉瀏覽器 ===
    driver.quit()
    print("瀏覽器已關閉。")

