from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.recycleview import RecycleView
from kivy.properties import StringProperty, ListProperty, NumericProperty
from kivy.clock import Clock
import requests

# Конфигурации

LOCAL_API_URL = "http://127.0.0.1:8000/api/crypto"

# Облачная функция Yandex Cloud
CLOUD_API_URL = "https://functions.yandexcloud.net/d4em1178lut2msnhso4e"

TIMEOUT = 10


# Карточка монеты 
class CryptoCard(BoxLayout):
    rank_text = StringProperty("—")
    symbol_text = StringProperty("—")
    name_text = StringProperty("—")
    cap_text = StringProperty("—")
    price_text = StringProperty("—")
    change_text = StringProperty("—")
    change_color = ListProperty([1, 1, 1, 1])


# RecycleView для списка карточек
class CryptoList(RecycleView):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.data = []


# Главное приложение
class CryptoApp(BoxLayout):
    current_page = NumericProperty(1)
    total_pages = NumericProperty(1)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        Clock.schedule_once(lambda dt: self.load_crypto(1), 0.5)

    @staticmethod
    def format_number(num):
        if num is None:
            return "—"
        if num >= 1e12:
            return f"{num / 1e12:.2f}T"
        if num >= 1e9:
            return f"{num / 1e9:.2f}B"
        if num >= 1e6:
            return f"{num / 1e6:.2f}M"
        if num >= 1e3:
            return f"{num / 1e3:.2f}K"
        return f"{num:.2f}"

    @staticmethod
    def format_price(num):
        if num is None:
            return "—"
        if num < 0.01:
            return f"${num:.6f}"
        if num < 1:
            return f"${num:.4f}"
        return f"${num:,.2f}"

    # Запрос с автоматическим переключением
    def load_crypto(self, page=1):
        if page < 1:
            return

        currency = self.ids.currency_spinner.text
        try:
            min_cap = float(self.ids.min_cap_input.text or 0)
        except ValueError:
            min_cap = 0.0

        params = {
            "vs_currency": currency,
            "min_market_cap": min_cap,
            "order": "market_cap_desc",
            "page": page,
            "per_page": 10,
        }

        # Пытаемся сначала локальный сервер
        result = self._try_request(LOCAL_API_URL, params)

        # Если локальный недоступен или вернул 5xx — переключаемся на облако
        if result is None:
            result = self._try_request(CLOUD_API_URL, params)

        if result is None:
            self.show_error("Не удалось подключиться ни к локальному серверу, ни к облаку")
            return

        data, source = result
        self.current_page = page
        self.render(data, source)

    def _try_request(self, url, params):
        """
        Возвращает (data, source) при успехе, None при ошибке.
        """
        try:
            resp = requests.get(url, params=params, timeout=TIMEOUT)

            # Если 5xx — считаем, что сервер недоступен, пробуем следующий
            if resp.status_code >= 500:
                return None

            data = resp.json()

            if resp.status_code != 200:
                # 4xx — ошибка клиента, не переключаемся
                return None

            source = "local" if "127.0.0.1" in url or "localhost" in url else "cloud"
            return (data, source)

        except requests.Timeout:
            return None
        except requests.RequestException:
            return None

    def render(self, data, source="local"):
        coins = data.get("coins", [])
        total = data.get("total_count", 0)
        top = data.get("top_coin")

        # Сводка с указанием источника
        source_label = "🏠 локально" if source == "local" else "☁️ облако"
        self.ids.total_label.text = f"Найдено: {total} ({source_label})"

        if top:
            self.ids.top_label.text = (
                f"Топ: {top['name']} ({top['symbol']}) — "
                f"{self.format_price(top['price'])}"
            )
        else:
            self.ids.top_label.text = "Топ: —"

        # Карточки
        cards = []
        for c in coins:
            change = c.get("change_24h_percent")
            if change is not None:
                sign = "+" if change >= 0 else ""
                change_text = f"{sign}{change:.2f}%"
                color = [0.29, 0.87, 0.50, 1] if change >= 0 else [0.97, 0.44, 0.44, 1]
            else:
                change_text = "—"
                color = [0.7, 0.7, 0.8, 1]

            cards.append({
                "rank_text": f"#{c.get('rank') or '—'}",
                "symbol_text": c.get("symbol", "—"),
                "name_text": c.get("name", "—"),
                "cap_text": f"Cap: {self.format_number(c.get('market_cap'))}",
                "price_text": self.format_price(c.get("price")),
                "change_text": change_text,
                "change_color": color,
            })

        self.ids.rv.data = cards

        # Пагинация
        per_page = 10
        if len(coins) < per_page:
            self.total_pages = self.current_page
        else:
            self.total_pages = self.current_page + 1

        self.ids.page_label.text = f"Страница {self.current_page}"
        self.ids.prev_btn.disabled = self.current_page <= 1
        self.ids.next_btn.disabled = self.current_page >= self.total_pages

    def show_error(self, message):
        self.ids.total_label.text = f"⚠️ {message}"
        self.ids.top_label.text = ""
        self.ids.rv.data = []


# ---------- Точка входа ----------
class CryptoMobileApp(App):
    def build(self):
        self.title = "Crypto Explorer"
        return CryptoApp()

    def load_kv(self, filename=None):
        import os
        kv_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "crypto.kv")
        with open(kv_path, "r", encoding="utf-8") as f:
            from kivy.lang import Builder
            Builder.load_string(f.read())
        return True


if __name__ == "__main__":
    CryptoMobileApp().run()
