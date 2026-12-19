# Module4 Forms

## Как развернуть проект

### Установить uv
```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```
### Обновить информацию о uv
```bash
source $HOME/.local/bin/env
```

### Копируем проект с Windows на Linux
```bash
cp -r ~/folder/New_project ~/Projects
```

### Переходим в папку проекта
```bash
cd New_project
```

### Создаем виртуальное окружение с наполнением из файла `pyproject.toml`
```bash
uv sync
```

### Запуск сайта с документацией по проекту, порт `8000`
```bash
uv run python -m http.server 8000 -d site
```

### Запуск django с другом портом(`8888`) в другом окне терминала
```bash
uv run python manage.py runserver localhost:8888
```