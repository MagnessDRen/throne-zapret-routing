# Throne Zapret Routing

Два удалённых профиля для Throne на основе официального [Proxy Russia Blocked](https://github.com/throneproj/routeprofiles).

| Профиль | URL для импорта |
| --- | --- |
| Proxy Russia Blocked | [routing-original.json](https://raw.githubusercontent.com/MagnessDRen/throne-zapret-routing/main/routing-original.json) |
| Proxy Russia Blocked + Zapret | [routing.json](https://raw.githubusercontent.com/MagnessDRen/throne-zapret-routing/main/routing.json) |

## Маршруты профиля с Zapret

| Трафик | Куда направляется |
| --- | --- |
| DNS | `hijack-dns` |
| YouTube и Discord | `direct` для работы через Zapret |
| TikTok | `proxy` через `geosite-tiktok` |
| GGsel и Plati | `proxy` для `ggsel.com`, `ggsel.net`, `plati.ru`, `plati.market` и их поддоменов |
| Остальные правила официального профиля | Наследуются в исходном порядке |
| Трафик без совпадения с правилами | `direct` |

Пользовательские правила идут перед первым активным правилом PROXY, после обработки DNS. `plati.ru` перенаправляет на `plati.market`, поэтому правило охватывает оба домена. Видимость каталога и поисковую выдачу определяют сами площадки. [Plati.Market](https://plati.ru/) · [Оферта GGsel](https://ggsel.net/public-offer/)

## Импорт и автообновление

Если профиль уже добавлен, откройте его в управлении маршрутизацией, включите автообновление для этого профиля и нажмите «Загрузить сейчас». Для нового профиля создайте удалённый профиль, вставьте URL JSON из таблицы, включите автообновление, загрузите правила и сохраните. Проверьте также глобальное автообновление профилей маршрутизации в Throne.

Ссылки для быстрого импорта в Windows. Скопируйте нужную ссылку в `Win + R`, если протокол `throne://` зарегистрирован в системе.

**Оба профиля**

```text
throne://remoteroute/aHR0cHM6Ly9yYXcuZ2l0aHVidXNlcmNvbnRlbnQuY29tL01hZ25lc3NEUmVuL3Rocm9uZS16YXByZXQtcm91dGluZy9tYWluL3JvdXRpbmctb3JpZ2luYWwuanNvbiNQcm94eSUyMFJ1c3NpYSUyMEJsb2NrZWQKaHR0cHM6Ly9yYXcuZ2l0aHVidXNlcmNvbnRlbnQuY29tL01hZ25lc3NEUmVuL3Rocm9uZS16YXByZXQtcm91dGluZy9tYWluL3JvdXRpbmcuanNvbiNQcm94eSUyMFJ1c3NpYSUyMEJsb2NrZWQlMjAlMkIlMjBaYXByZXQ
```

**Оригинальный профиль**

```text
throne://remoteroute/aHR0cHM6Ly9yYXcuZ2l0aHVidXNlcmNvbnRlbnQuY29tL01hZ25lc3NEUmVuL3Rocm9uZS16YXByZXQtcm91dGluZy9tYWluL3JvdXRpbmctb3JpZ2luYWwuanNvbiNQcm94eSUyMFJ1c3NpYSUyMEJsb2NrZWQ
```

**Профиль с Zapret**

```text
throne://remoteroute/aHR0cHM6Ly9yYXcuZ2l0aHVidXNlcmNvbnRlbnQuY29tL01hZ25lc3NEUmVuL3Rocm9uZS16YXByZXQtcm91dGluZy9tYWluL3JvdXRpbmcuanNvbiNQcm94eSUyMFJ1c3NpYSUyMEJsb2NrZWQlMjAlMkIlMjBaYXByZXQ
```

В обработчике системной ссылки Throne показывает общий флажок «Автообновление». В диалоге управления маршрутизацией при импорте из буфера флажок может остаться выключенным. В таком случае включите его в каждом добавленном профиле. Формат ссылки передаёт URL и имена профилей. [Парсер ссылок Throne](https://github.com/throneproj/Throne/blob/b8882a803d5a9d2b05146efbbd579bbbfd5b45d1/src/database/entities/RouteProfile.cpp#L854) · [Обработчик системной ссылки](https://github.com/throneproj/Throne/blob/b8882a803d5a9d2b05146efbbd579bbbfd5b45d1/src/ui/mainWindow/mainwindow_deeplink.cpp#L225) · [Импорт из буфера](https://github.com/throneproj/Throne/blob/b8882a803d5a9d2b05146efbbd579bbbfd5b45d1/src/ui/setting/dialog_manage_routes.cpp#L1064)

## Как обновляется репозиторий

GitHub Actions запускает тесты и генерацию каждые шесть часов и по кнопке **Run workflow** в основной ветке. Исходный URL задаёт переменная репозитория `UPSTREAM_URL`. Временные сетевые ошибки вызывают до двух повторных попыток. Если генерация завершается с ошибкой, workflow сохраняет опубликованные профили и показывает ошибку в Actions. Запись UTC-месяца в `keepalive.txt` может обновиться отдельно.

GitHub документирует отключение расписания после 60 дней без активности в публичном репозитории. Документация не уточняет, продлевают ли этот срок коммиты через `GITHUB_TOKEN`. [Документация GitHub](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule)

Throne отдельно загружает JSON профиля и наборы GeoSite/GeoIP. [Запуски GitHub Actions](https://github.com/MagnessDRen/throne-zapret-routing/actions/workflows/update.yml) · [Каталог наборов Throne](https://github.com/throneproj/routeprofiles/blob/rule-set/srslist.h)

## Диагностика маршрутов и входящих подключений

- После загрузки профиля откройте GGsel, Plati и TikTok и проверьте правило и исходящий маршрут в списке подключений Throne. Затем проверьте YouTube и Discord с запущенным Zapret. В версиях Throne с просмотром совпавшего правила в списке подключений видно, какое правило сработало. [Релизы Throne](https://github.com/throneproj/Throne/releases)
- Для браузера в режиме системного прокси проверьте, что браузер использует mixed-вход Throne. Для приложения, которое игнорирует системный прокси, проверьте тот же маршрут в режиме TUN. Настройки входов относятся к клиенту Throne, а публикуемый JSON задаёт выбор исходящего маршрута. [Быстрый старт Throne](https://throneproj.github.io/get_started/configuration/)
- Если сайт открывается, а поиск или каталог зависает, посмотрите, какой домен указан у неудачного запроса в сети браузера, и сопоставьте его со списком подключений Throne. Так можно проверить, нужен ли отдельный маршрут для конкретного API или CDN. Если отсутствует весь набор TikTok, проверьте в журнале загрузку `geosite-tiktok` с выбранного зеркала.
