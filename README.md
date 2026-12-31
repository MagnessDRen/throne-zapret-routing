# Throne Zapret Routing

Четыре удалённых профиля для Throne на основе официальных [Proxy Russia Blocked и Bypass Russia](https://github.com/throneproj/routeprofiles).

| Профиль | URL для импорта |
| --- | --- |
| Proxy Russia Blocked | [routing-original.json](https://raw.githubusercontent.com/MagnessDRen/throne-zapret-routing/main/routing-original.json) |
| Proxy Russia Blocked +Zapret | [routing.json](https://raw.githubusercontent.com/MagnessDRen/throne-zapret-routing/main/routing.json) |
| Bypass Russia | [bypass-russia-original.json](https://raw.githubusercontent.com/MagnessDRen/throne-zapret-routing/main/bypass-russia-original.json) |
| Bypass Russia +Zapret | [bypass-russia.json](https://raw.githubusercontent.com/MagnessDRen/throne-zapret-routing/main/bypass-russia.json) |

## Маршруты четырёх профилей

| Трафик | Куда направляется |
| --- | --- |
| DNS | Throne добавляет `hijack-dns` при сборке обычного профиля. Явное правило из старых исходников сохраняется. |
| Antigravity | В Windows процессы Antigravity.exe, language_server.exe, language_server_windows_x64.exe и agy.exe идут через VPN даже при обращении к YouTube. Правило охватывает и одноимённые процессы других программ. |
| Google | Домены Google, API и адреса из geoip-google идут через VPN. В вариантах +Zapret распознанные домены YouTube имеют приоритет для остальных приложений. |
| YouTube и Discord | `direct` в вариантах с Zapret, по правилам исходных профилей в базовых вариантах |
| Telegram и TikTok | `proxy` во всех четырёх профилях через `geoip-telegram`, `geosite-telegram` и `geosite-tiktok` |
| GGsel и Plati | `proxy` для `ggsel.com`, `ggsel.net`, `plati.ru`, `plati.market` и их поддоменов |
| Spotify и Netflix | `proxy` во всех четырёх профилях через `geosite-spotify` и `geosite-netflix` |
| Остальные правила официального профиля | Наследуются в исходном порядке |
| Трафик без совпадения с правилами | `direct` в Proxy Russia Blocked, `proxy` в Bypass Russia |

Запустите Zapret отдельно. Проверьте в журнале Throne, что видео с googlevideo.com идёт напрямую, а accounts.google.com и запросы Antigravity идут через proxy. Общая авторизация Google остаётся на VPN. Если домен скрыт, общий IP Google может отправить видео через VPN. Набор geoip-google также может затронуть сторонние сайты на инфраструктуре Google. Для неизвестных адресов предпочтителен Bypass Russia +Zapret с маршрутом proxy по умолчанию. Профиль не переключает системный DNS и не защищает соединения вне Throne.

Throne помещает перехват DNS перед правилами профиля. В Bypass Russia прямой маршрут для локальной сети предшествует пользовательским исключениям. Во всех четырёх профилях исключения идут перед общими правилами российских сайтов. Варианты с Zapret направляют напрямую YouTube, домены Discord и IP его голосовых серверов. Базовые варианты сохраняют URL с суффиксом `-original.json`. [Сборка маршрутов в Throne 1.4.7](https://github.com/throneproj/Throne/blob/1.4.7/src/configs/generate_route.cpp#L365-L401)

`plati.ru` перенаправляет на `plati.market`, поэтому правило охватывает оба домена. Маршрут через VPN определяет выходной IP. Видимость каталога, поисковую выдачу и доступ к контенту определяют сами площадки. [Plati.Market](https://plati.ru/) · [Оферта GGsel](https://ggsel.net/public-offer/) · [Spotify](https://support.spotify.com/us/article/where-spotify-is-available/) · [Netflix](https://help.netflix.com/ru/node/14164)

## Импорт и автообновление

Если профиль уже добавлен, откройте его в управлении маршрутизацией, включите автообновление для этого профиля и нажмите «Загрузить сейчас». Для нового профиля создайте удалённый профиль, вставьте URL JSON из таблицы, включите автообновление, загрузите правила и сохраните. Проверьте также глобальное автообновление профилей маршрутизации в Throne.

Ссылки для быстрого импорта в Windows. Скопируйте нужную ссылку в `Win + R`, если протокол `throne://` зарегистрирован в системе.

**Все четыре профиля**

```text
throne://remoteroute/aHR0cHM6Ly9yYXcuZ2l0aHVidXNlcmNvbnRlbnQuY29tL01hZ25lc3NEUmVuL3Rocm9uZS16YXByZXQtcm91dGluZy9tYWluL3JvdXRpbmctb3JpZ2luYWwuanNvbiNQcm94eSUyMFJ1c3NpYSUyMEJsb2NrZWQKaHR0cHM6Ly9yYXcuZ2l0aHVidXNlcmNvbnRlbnQuY29tL01hZ25lc3NEUmVuL3Rocm9uZS16YXByZXQtcm91dGluZy9tYWluL3JvdXRpbmcuanNvbiNQcm94eSUyMFJ1c3NpYSUyMEJsb2NrZWQlMjArWmFwcmV0Cmh0dHBzOi8vcmF3LmdpdGh1YnVzZXJjb250ZW50LmNvbS9NYWduZXNzRFJlbi90aHJvbmUtemFwcmV0LXJvdXRpbmcvbWFpbi9ieXBhc3MtcnVzc2lhLW9yaWdpbmFsLmpzb24jQnlwYXNzJTIwUnVzc2lhCmh0dHBzOi8vcmF3LmdpdGh1YnVzZXJjb250ZW50LmNvbS9NYWduZXNzRFJlbi90aHJvbmUtemFwcmV0LXJvdXRpbmcvbWFpbi9ieXBhc3MtcnVzc2lhLmpzb24jQnlwYXNzJTIwUnVzc2lhJTIwK1phcHJldA
```

**Оба профиля Proxy Russia Blocked**

```text
throne://remoteroute/aHR0cHM6Ly9yYXcuZ2l0aHVidXNlcmNvbnRlbnQuY29tL01hZ25lc3NEUmVuL3Rocm9uZS16YXByZXQtcm91dGluZy9tYWluL3JvdXRpbmctb3JpZ2luYWwuanNvbiNQcm94eSUyMFJ1c3NpYSUyMEJsb2NrZWQKaHR0cHM6Ly9yYXcuZ2l0aHVidXNlcmNvbnRlbnQuY29tL01hZ25lc3NEUmVuL3Rocm9uZS16YXByZXQtcm91dGluZy9tYWluL3JvdXRpbmcuanNvbiNQcm94eSUyMFJ1c3NpYSUyMEJsb2NrZWQlMjArWmFwcmV0
```

**Proxy Russia Blocked**

```text
throne://remoteroute/aHR0cHM6Ly9yYXcuZ2l0aHVidXNlcmNvbnRlbnQuY29tL01hZ25lc3NEUmVuL3Rocm9uZS16YXByZXQtcm91dGluZy9tYWluL3JvdXRpbmctb3JpZ2luYWwuanNvbiNQcm94eSUyMFJ1c3NpYSUyMEJsb2NrZWQ
```

**Proxy Russia Blocked +Zapret**

```text
throne://remoteroute/aHR0cHM6Ly9yYXcuZ2l0aHVidXNlcmNvbnRlbnQuY29tL01hZ25lc3NEUmVuL3Rocm9uZS16YXByZXQtcm91dGluZy9tYWluL3JvdXRpbmcuanNvbiNQcm94eSUyMFJ1c3NpYSUyMEJsb2NrZWQlMjArWmFwcmV0
```

В обработчике системной ссылки Throne показывает общий флажок «Автообновление». В диалоге управления маршрутизацией при импорте из буфера флажок может остаться выключенным. В таком случае включите его в каждом добавленном профиле. Формат ссылки передаёт URL и имена профилей. [Парсер ссылок Throne](https://github.com/throneproj/Throne/blob/b8882a803d5a9d2b05146efbbd579bbbfd5b45d1/src/database/entities/RouteProfile.cpp#L854) · [Обработчик системной ссылки](https://github.com/throneproj/Throne/blob/b8882a803d5a9d2b05146efbbd579bbbfd5b45d1/src/ui/mainWindow/mainwindow_deeplink.cpp#L225) · [Импорт из буфера](https://github.com/throneproj/Throne/blob/b8882a803d5a9d2b05146efbbd579bbbfd5b45d1/src/ui/setting/dialog_manage_routes.cpp#L1064)

## Как обновляется репозиторий

GitHub Actions запускает тесты и генерацию каждые шесть часов и по кнопке **Run workflow** в основной ветке. Переменная репозитория `UPSTREAM_URL` задаёт источник Proxy Russia Blocked. Bypass Russia загружается из официального репозитория Throne без дополнительной настройки. Временные сетевые ошибки вызывают до двух повторных попыток. Если генерация завершается с ошибкой, workflow сохраняет все четыре опубликованных профиля и показывает ошибку в Actions. Запись UTC-месяца в `keepalive.txt` может обновиться отдельно.

GitHub документирует отключение расписания после 60 дней без активности в публичном репозитории. Документация не уточняет, продлевают ли этот срок коммиты через `GITHUB_TOKEN`. [Документация GitHub](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule)

Throne отдельно загружает JSON профиля и наборы GeoSite/GeoIP. [Запуски GitHub Actions](https://github.com/MagnessDRen/throne-zapret-routing/actions/workflows/update.yml) · [Каталог наборов Throne](https://github.com/throneproj/routeprofiles/blob/rule-set/srslist.h)

## Диагностика маршрутов и входящих подключений

- После загрузки профиля откройте GGsel, Plati и TikTok и проверьте правило и исходящий маршрут в списке подключений Throne. Затем проверьте YouTube и Discord с запущенным Zapret. В версиях Throne с просмотром совпавшего правила в списке подключений видно, какое правило сработало. [Релизы Throne](https://github.com/throneproj/Throne/releases)
- Для браузера в режиме системного прокси проверьте, что браузер использует mixed-вход Throne. Для приложения, которое игнорирует системный прокси, проверьте тот же маршрут в режиме TUN. Настройки входов относятся к клиенту Throne, а публикуемый JSON задаёт выбор исходящего маршрута. [Быстрый старт Throne](https://throneproj.github.io/get_started/configuration/)
- Если сайт открывается, а поиск или каталог зависает, посмотрите, какой домен указан у неудачного запроса в сети браузера, и сопоставьте его со списком подключений Throne. Так можно проверить, нужен ли отдельный маршрут для конкретного API или CDN. Если отсутствует весь набор TikTok, проверьте в журнале загрузку `geosite-tiktok` с выбранного зеркала.
