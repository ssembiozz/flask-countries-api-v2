# Страны: язык и население
ТУСУР, лабораторная № 2, вариант 2. С. А. Яцына, з-434П8-4.

Python 3.11. Установка: `python -m pip install -r requirements.txt`.
Тесты: `python -m unittest -v`. Запуск: `python main.py`.
Swagger: http://127.0.0.1:5000/swagger/.

Основной API: `/api/countries/`, `/api/countries/{id}`, `/api/countries/statistics/{field}`. Сортировка: `?sort_by=population&order=desc`. DELETE требует `?confirm=true`, устанавливает deleted=1; удалённые записи исключаются из чтения, обновления и статистики.

Верификация: отдельный API `/api/disease/` и `/api/disease/{id}`. POST принимает данные из задания преподавателя. GET возвращает SHA-256 нормализованного тела в X-Verify-Hash. Токен проверяется при POST.

Render: Python 3.11.11, build `pip install -r requirements.txt`, start `gunicorn main:app --workers 1 --timeout 120`. SQLite хранит данные между запросами и перезапусками процесса при сохранении файла. На бесплатном Render файловая система временная: после нового деплоя или замены экземпляра записи могут исчезнуть. Выполняйте верификацию после последнего деплоя.
