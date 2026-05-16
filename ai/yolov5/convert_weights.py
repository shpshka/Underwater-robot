import torch

# Путь к весам модели на Windows
windows_weights_path = "runs/train/exp7/weights/best.pt"

# Путь для сохранения весов в Linux-совместимом формате
linux_weights_path = "runs/train/exp7/weights/linux_best.pt"

try:
    print("Пересохранение весов с корректировкой путей...")

    # Загрузка модели
    model_data = torch.load(windows_weights_path, map_location='cpu')

    # Проверка структуры файла
    if isinstance(model_data, dict) and 'model' in model_data:
        # Приведение модели в формат CPU и пересохранение
        model_data['model'] = model_data['model'].float().cpu()
        torch.save(model_data, linux_weights_path)
        print(f"Весовая модель успешно пересохранена в {linux_weights_path}")
    else:
        print("Ошибка: структура файла модели не поддерживается.")
except Exception as e:
    print(f"Ошибка при пересохранении модели: {e}")
