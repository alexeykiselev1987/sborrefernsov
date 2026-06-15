import os
import time
import requests
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from PIL import Image
import io

def get_user_input():
    """Получение параметров от пользователя"""
    print("=" * 50)
    print("НАСТРОЙКА СБОРА ИЗОБРАЖЕНИЙ")
    print("=" * 50)
    
    # Ввод поискового запроса
    search_query = input("Введите поисковый запрос (например: 'стулья СССР'): ").strip()
    while not search_query:
        print("Ошибка: Запрос не может быть пустым!")
        search_query = input("Введите поисковый запрос: ").strip()
    
    # Ввод пути для сохранения
    default_folder = r"C:\Users\3D модели на продажу\Desktop\антиквариат\Стулья"
    save_folder = input(f"Введите путь для сохранения (по умолчанию: {default_folder}): ").strip()
    if not save_folder:
        save_folder = default_folder
        print(f"Используется путь по умолчанию: {save_folder}")
    
    # Ввод количества изображений
    while True:
        try:
            num_images_input = input("Введите количество изображений (по умолчанию: 20): ").strip()
            if not num_images_input:
                num_images = 20
                print("Используется значение по умолчанию: 20")
                break
            else:
                num_images = int(num_images_input)
                if num_images > 0:
                    break
                else:
                    print("Ошибка: Количество должно быть больше 0!")
        except ValueError:
            print("Ошибка: Введите целое число!")
    
    # Добавляем запрос к пути сохранения
    search_folder_name = search_query.replace(" ", "_").replace(":", "").replace("\\", "").replace("/", "")
    full_save_path = os.path.join(save_folder, search_folder_name)
    
    # Подтверждение параметров
    print("\n" + "=" * 50)
    print("ПОДТВЕРЖДЕНИЕ ПАРАМЕТРОВ:")
    print(f"Поисковый запрос: {search_query}")
    print(f"Папка сохранения: {full_save_path}")
    print(f"Количество изображений: {num_images}")
    print("=" * 50)
    
    confirm = input("\nЗапустить сбор с этими параметрами? (да/нет): ").strip().lower()
    
    if confirm in ['да', 'yes', 'y', 'д']:
        return search_query, full_save_path, num_images
    else:
        print("Сбор отменен.")
        exit()

def setup_driver():
    """Настройка Chrome драйвера"""
    chrome_options = Options()
    chrome_options.add_argument("--start-maximized")
    chrome_options.add_argument("--disable-notifications")
    # Раскомментируйте для headless режима (без GUI)
    # chrome_options.add_argument("--headless")
    chrome_options.add_experimental_option('excludeSwitches', ['enable-logging'])
    
    # Автопоиск chromedriver или запрос пути
    try:
        service = Service()  # Автоматический поиск в PATH
        driver = webdriver.Chrome(service=service, options=chrome_options)
    except Exception as e:
        print(f"\nНе удалось найти chromedriver автоматически.")
        chromedriver_path = input("Укажите полный путь к chromedriver.exe: ").strip()
        service = Service(chromedriver_path)
        driver = webdriver.Chrome(service=service, options=chrome_options)
    
    return driver

def create_folder(folder_path):
    """Создание папки для сохранения изображений"""
    try:
        if not os.path.exists(folder_path):
            os.makedirs(folder_path)
            print(f"✓ Папка создана: {folder_path}")
        else:
            print(f"✓ Папка уже существует: {folder_path}")
        return folder_path
    except Exception as e:
        print(f"✗ Ошибка создания папки {folder_path}: {e}")
        print("Попробуйте другой путь или проверьте права доступа.")
        exit()

def search_and_collect_images(driver, query, save_folder, num_images):
    """
    Поиск и сбор изображений с Google Images
    """
    
    print(f"\nПоиск изображений по запросу: '{query}'")
    
    # Переходим на Google Images
    driver.get("https://images.google.com")
    
    try:
        # Принимаем куки, если появится окно
        time.sleep(2)
        cookie_buttons = driver.find_elements(By.XPATH, "//button[contains(text(), 'Принимаю') or contains(text(), 'Accept')]")
        if cookie_buttons:
            cookie_buttons[0].click()
            time.sleep(1)
    except:
        pass
    
    # Вводим поисковый запрос
    try:
        search_box = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.NAME, "q"))
        )
        search_box.clear()
        search_box.send_keys(query)
        search_box.send_keys(Keys.RETURN)
        
        time.sleep(3)
    except Exception as e:
        print(f"✗ Ошибка при поиске: {e}")
        return []
    
    # Собираем ссылки на изображения
    image_urls = set()
    images_downloaded = 0
    
    while images_downloaded < num_images:
        # Прокручиваем страницу
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(2)
        
        # Находим все миниатюры изображений
        try:
            thumbnails = driver.find_elements(By.CSS_SELECTOR, "img.Q4LuWd, img.rg_i")
        except:
            thumbnails = []
        
        for img in thumbnails:
            if images_downloaded >= num_images:
                break
            
            try:
                # Кликаем на миниатюру, чтобы открыть большую версию
                img.click()
                time.sleep(1.5)
                
                # Ищем большое изображение
                big_images = driver.find_elements(By.CSS_SELECTOR, "img.n3VNCb, img.iPVvYb, img.sFlh5c")
                
                for big_img in big_images:
                    src = big_img.get_attribute('src')
                    
                    if src and ('http' in src) and (src not in image_urls):
                        # Проверяем, что это прямая ссылка на изображение
                        if any(ext in src.lower() for ext in ['.jpg', '.jpeg', '.png', '.webp']):
                            image_urls.add(src)
                            
                            # Скачиваем изображение
                            if download_image(src, images_downloaded + 1, save_folder):
                                images_downloaded += 1
                                print(f"  [{images_downloaded}/{num_images}] Загружено изображение")
                            
                            break
                
            except Exception as e:
                continue
        
        # Проверяем, есть ли кнопка "Еще результаты"
        try:
            more_button = driver.find_elements(By.CSS_SELECTOR, ".mye4qd, .LZ47I")
            if more_button:
                more_button[0].click()
                time.sleep(2)
        except:
            pass
    
    return images_downloaded

def download_image(url, index, save_folder):
    """Скачивание и сохранение изображения"""
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        response = requests.get(url, headers=headers, timeout=10, stream=True)
        response.raise_for_status()
        
        # Определяем расширение файла
        content_type = response.headers.get('content-type', '')
        if 'jpeg' in content_type or 'jpg' in content_type:
            ext = '.jpg'
        elif 'png' in content_type:
            ext = '.png'
        elif 'webp' in content_type:
            ext = '.webp'
        else:
            # Пробуем определить по URL
            if '.jpg' in url.lower() or '.jpeg' in url.lower():
                ext = '.jpg'
            elif '.png' in url.lower():
                ext = '.png'
            else:
                ext = '.jpg'
        
        # Сохраняем изображение
        filename = os.path.join(save_folder, f"{index}{ext}")
        
        with open(filename, 'wb') as f:
            for chunk in response.iter_content(chunk_size=8192):
                if chunk:
                    f.write(chunk)
        
        return True
        
    except Exception as e:
        print(f"  Ошибка при скачивании изображения {index}: {e}")
        return False

def filter_images_by_quality(save_folder, min_size_kb=100):
    """Фильтрация изображений по размеру"""
    print("\nФильтрация изображений по качеству...")
    
    valid_images = []
    for filename in os.listdir(save_folder):
        filepath = os.path.join(save_folder, filename)
        
        if os.path.isfile(filepath):
            file_size_kb = os.path.getsize(filepath) / 1024
            
            if file_size_kb >= min_size_kb:
                valid_images.append(filepath)
            else:
                os.remove(filepath)
                print(f"  Удалено {filename} (размер: {file_size_kb:.1f} KB)")
    
    # Переименовываем оставшиеся изображения
    for i, filepath in enumerate(sorted(valid_images), 1):
        ext = os.path.splitext(filepath)[1]
        new_name = os.path.join(save_folder, f"{i}{ext}")
        os.rename(filepath, new_name)
    
    return len(valid_images)

def main():
    """Основная функция"""
    print("=" * 50)
    print("СКРИПТ АВТОМАТИЧЕСКОГО СБОРА ИЗОБРАЖЕНИЙ")
    print("=" * 50)
    
    # Получаем параметры от пользователя
    SEARCH_QUERY, SAVE_FOLDER, NUM_IMAGES = get_user_input()
    
    # Создаем папку для сохранения
    create_folder(SAVE_FOLDER)
    
    # Настраиваем драйвер
    print("\nЗапуск браузера...")
    driver = setup_driver()
    
    try:
        # Собираем изображения
        downloaded = search_and_collect_images(
            driver, 
            SEARCH_QUERY, 
            SAVE_FOLDER, 
            NUM_IMAGES
        )
        
        print(f"\n{'='*50}")
        print(f"СБОР ЗАВЕРШЕН!")
        print(f"Успешно загружено: {downloaded}/{NUM_IMAGES} изображений")
        print(f"Папка с изображениями: {SAVE_FOLDER}")
        
        # Фильтрация по качеству
        valid_count = filter_images_by_quality(SAVE_FOLDER)
        print(f"После фильтрации осталось: {valid_count} изображений")
        
        # Показываем содержимое папки
        print(f"\nСодержимое папки:")
        files = os.listdir(SAVE_FOLDER)
        for file in sorted(files):
            size_kb = os.path.getsize(os.path.join(SAVE_FOLDER, file)) / 1024
            print(f"  {file} ({size_kb:.1f} KB)")
        
    except Exception as e:
        print(f"\n✗ Критическая ошибка: {e}")
    
    finally:
        # Закрываем браузер
        driver.quit()
        print("\nБраузер закрыт.")
        print("\nСкрипт завершил работу.")
        
        # Открываем папку с результатами
        try:
            os.startfile(SAVE_FOLDER)
        except:
            pass

if __name__ == "__main__":
    main()
