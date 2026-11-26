# Практическая работа №3. Настройка CI/CD — Ипотечный калькулятор

Веб-приложение на Python (Flask) для расчёта ипотеки: аннуитетный и дифференцированный платёж,
переплата, полный график погашения. После каждого `push` в ветку `main` GitHub Actions
автоматически проверяет код линтером, запускает тесты, собирает Docker-образ и выкатывает
новую версию на продуктовую ВМ.

```
Локальный ПК ──git push──▶ GitHub ───────────────────────▶ Self-hosted runner на прод-ВМ (Linux)
 (разработка)               │ lint → test (облако GitHub)      build → deploy
                            └─────────────────────────────▶   docker run → http://<IP_ВМ>:8000
```

## Структура проекта

```
mortgage-calc/
├── mortgage/calculator.py      # бизнес-логика (класс MortgageCalculator)
├── app.py                      # веб-интерфейс Flask + REST API
├── templates/index.html        # страница калькулятора
├── tests/
│   ├── test_calculator.py      # модульные тесты расчётов (20 тестов)
│   └── test_app.py             # тесты веб-интерфейса и API (6 тестов)
├── Dockerfile                  # сборка образа (gunicorn)
├── .github/workflows/ci-cd.yml # пайплайн CI/CD (GitHub Actions)
├── requirements.txt            # зависимости приложения
├── requirements-dev.txt        # + pytest, pytest-cov, flake8
├── .flake8, pytest.ini         # настройки линтера и тестов
```

## Пайплайн (`.github/workflows/ci-cd.yml`)

| Стадия   | Где выполняется        | Что делает                                              |
|----------|------------------------|---------------------------------------------------------|
| `lint`   | облако GitHub          | `flake8 .` — проверка стиля кода                        |
| `test`   | облако GitHub          | `pytest` с отчётом о покрытии                           |
| `build`  | прод-ВМ (self-hosted)  | `docker build` — образ с тегом по хешу коммита          |
| `deploy` | прод-ВМ (self-hosted)  | перезапуск контейнера и проверка `/health`              |

Стадии идут строго по очереди: если упал линтер или тесты, сборка и деплой не запускаются.
На pull request выполняются только `lint` и `test`.

## Запуск локально

```bash
python3 -m venv venv && source venv/bin/activate
pip install -r requirements-dev.txt
python app.py                 # http://localhost:8000
flake8 .                      # линтер
pytest -v --cov=mortgage      # тесты с покрытием
```

## Что проверяют тесты

* эталонное значение аннуитетного платежа (2,4 млн ₽, 12 %, 10 лет → 34 433,03 ₽);
* аннуитетные платежи равны, дифференцированные убывают;
* кредит полностью погашается (остаток = 0, сумма основного долга = сумме кредита);
* дифференцированная схема даёт меньшую переплату, чем аннуитетная;
* при ставке 0 % переплаты нет;
* в каждом платеже «основной долг + проценты = платёж»;
* некорректный ввод (отрицательные значения, взнос ≥ стоимости, срок вне 1–50 лет и т. д.) отклоняется;
* веб-страница и API отвечают корректно, ошибки показываются пользователю.

---

## Настройка

### 1. Репозиторий на GitHub

На https://github.com → **New repository** → `mortgage-calc` (без README). На локальном ПК:

```bash
cd mortgage-calc
git init
git add .
git commit -m "Initial commit"
git branch -M main
git remote add origin https://github.com/<ваш_логин>/mortgage-calc.git
git push -u origin main
```

Первый push запустит пайплайн: `lint` и `test` пройдут, а `build` будет ждать runner
(статус *Queued*) — это нормально, runner подключаем на следующих шагах.

### 2. Продуктовая ВМ (Ubuntu 22.04/24.04 в VirtualBox/VMware)

```bash
sudo apt update
sudo apt install -y git curl docker.io
sudo systemctl enable --now docker
sudo usermod -aG docker $USER      # пользователь, под которым будет работать runner
```

После `usermod` выйдите из сессии и зайдите снова (или перезагрузите ВМ),
чтобы группа `docker` применилась.

### 3. Self-hosted runner на ВМ

1. В репозитории: **Settings → Actions → Runners → New self-hosted runner → Linux / x64**.
2. На ВМ выполнить команды со страницы GitHub (скачивание и распаковка), например:
   ```bash
   mkdir actions-runner && cd actions-runner
   curl -o actions-runner.tar.gz -L <ссылка_со_страницы_GitHub>
   tar xzf actions-runner.tar.gz
   ```
3. Зарегистрировать runner с меткой `prod` (токен — со страницы GitHub):
   ```bash
   ./config.sh --url https://github.com/<ваш_логин>/mortgage-calc \
               --token <ТОКЕН> --labels prod --unattended
   ```
4. Установить как сервис, чтобы runner работал постоянно и после перезагрузки:
   ```bash
   sudo ./svc.sh install $USER
   sudo ./svc.sh start
   sudo ./svc.sh status
   ```
5. В **Settings → Actions → Runners** runner должен быть в статусе **Idle** (зелёный).
   Ожидавшая сборка запустится сама; либо **Actions → CI/CD → Re-run all jobs**.

После успешного деплоя приложение доступно по адресу `http://<IP_ВМ>:8000`
(IP смотреть командой `ip a`; в VirtualBox удобнее сетевой режим «Сетевой мост»).

> **Безопасность.** GitHub не рекомендует self-hosted runner для публичных репозиториев:
> чужой pull request может выполнить код на вашей ВМ. Сделайте репозиторий **приватным**.

---

## Демонстрация (сценарий защиты)

1. **Приложение.** Открыть `http://<IP_ВМ>:8000`, посчитать ипотеку, показать график платежей.
   В подвале страницы — текущая версия.
2. **Тесты.** Локально `pytest -v` → `26 passed`. Затем показать job `test` во вкладке **Actions**.
3. **Тесты ловят ошибку.** В `mortgage/calculator.py` в `monthly_rate` заменить `/ 12` на `/ 10`,
   закоммитить и запушить → пайплайн падает на `test`, `build` и `deploy` пропущены,
   на сайте старая версия.
4. **Линтер ловит ошибку.** Добавить в `app.py` строку `import os, sys` → падает `lint`.
5. **Автоматический деплой.** Вернуть код, в `mortgage/__init__.py` поставить
   `__version__ = "1.1.0"`, запушить → после зелёного пайплайна обновить страницу —
   в подвале `Версия 1.1.0`.
6. **На ВМ:** `docker ps` — работает контейнер `mortgage-calc`;
   `docker images mortgage-calc` — образы с хешами коммитов.

## Частые проблемы

| Симптом | Решение |
|---|---|
| `build` висит в *Queued* | runner не запущен или нет метки `prod`: `sudo ./svc.sh status`, проверить метки в Settings → Runners |
| `permission denied ... docker.sock` | пользователь runner не в группе `docker`: `sudo usermod -aG docker $USER`, затем `sudo ./svc.sh stop && sudo ./svc.sh start` |
| `port is already allocated` | порт 8000 занят: `sudo ss -tlnp \| grep 8000`, остановить процесс или сменить `APP_PORT` в workflow |
| Сайт не открывается с хост-машины | сеть ВМ в режиме NAT: включить «Сетевой мост» или проброс порта 8000 |
