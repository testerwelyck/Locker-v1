from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.core.window import Window
from kivy.clock import Clock
from kivy.utils import platform
import time

PASSWORD = "123412344"
MAX_ATTEMPTS = 10
BLOCK_SECONDS = 2 * 60 * 60  # 2 часа

MUSIC_FILE = "song.mp3"


def play_music():
    if platform != "android" or not MUSIC_FILE:
        return None
    try:
        from jnius import autoclass
        MediaPlayer = autoclass("android.media.MediaPlayer")
        PythonActivity = autoclass("org.kivy.android.PythonActivity")
        activity = PythonActivity.mActivity
        player = MediaPlayer()
        player.setDataSource(MUSIC_FILE)
        player.prepare()
        player.setLooping(True)
        player.start()
        return player
    except Exception as e:
        print("Music error:", e)
        return None


class LockerApp(App):
    def build(self):
        Window.fullscreen = True
        Window.clearcolor = (0, 0, 0, 1)
        Window.bind(on_keyboard=self.on_key)

        self.entered = ""
        self.attempts = 0
        self.blocked_until = 0
        self.block_timer = None
        self.player = play_music()

        root = BoxLayout(orientation="vertical", padding=20, spacing=15)

        # Заголовок
        root.add_widget(Label(
            text="ПРИВЕТ БРАТАН,\nТЫ СЛОМАЛ СВОЙ ТЕЛЕФОН)",
            font_size="18sp",
            color=(1, 0, 0, 1),
            halign="center",
            valign="middle",
            size_hint_y=0.25
        ))

        # Отображение введённого пароля
        self.display = Label(
            text="",
            font_size="26sp",
            color=(0, 1, 0, 1),
            halign="center",
            valign="middle",
            size_hint_y=None,
            height=60
        )
        root.add_widget(self.display)

        # Счётчик попыток
        self.attempts_label = Label(
            text="Попыток осталось: 10",
            font_size="16sp",
            color=(1, 1, 0, 1),
            halign="center",
            size_hint_y=None,
            height=30
        )
        root.add_widget(self.attempts_label)

        # Кнопки
        grid = GridLayout(cols=3, spacing=10, size_hint_y=0.55)
        self.buttons = []

        keys = [
            "1", "2", "3",
            "4", "5", "6",
            "7", "8", "9",
            "⌫", "0", "РАЗБЛОК"
        ]

        for key in keys:
            btn = Button(
                text=key,
                font_size="24sp",
                background_normal="",
                background_color=(0.2, 0.2, 0.2, 1),
                color=(0, 1, 0, 1),
                on_press=self.on_press
            )
            self.buttons.append(btn)
            grid.add_widget(btn)

        root.add_widget(grid)

        # Статус
        self.status = Label(
            text="",
            font_size="18sp",
            color=(1, 0, 0, 1),
            halign="center",
            size_hint_y=None,
            height=50
        )
        root.add_widget(self.status)

        return root

    def on_key(self, window, key, *args):
        if key == 27:  # "Назад"
            return True
        return False

    def set_buttons_enabled(self, enabled):
        for b in self.buttons:
            b.disabled = not enabled

    def on_press(self, instance):
        # Если заблокировано — ничего не делаем
        if time.time() < self.blocked_until:
            return

        key = instance.text

        if key == "⌫":
            self.entered = self.entered[:-1]
        elif key == "РАЗБЛОК":
            self.check_password()
            return
        else:
            if len(self.entered) < 20:
                self.entered += key

        self.display.text = self.entered

    def check_password(self):
        if self.entered == PASSWORD:
            self.status.text = "✅ ДОСТУП РАЗРЕШЁН"
            self.status.color = (0, 1, 0, 1)
            if self.player:
                try:
                    self.player.stop()
                    self.player.release()
                except Exception:
                    pass
            Window.unbind(on_keyboard=self.on_key)
            Clock.schedule_once(lambda dt: self.stop(), 1)
            return

        # Неверный пароль
        self.attempts += 1
        remaining = MAX_ATTEMPTS - self.attempts

        self.status.text = f"❌ НЕВЕРНЫЙ ПАРОЛЬ. Осталось попыток: {remaining}"
        self.status.color = (1, 0, 0, 1)
        self.entered = ""
        self.display.text = ""
        self.attempts_label.text = f"Попыток осталось: {remaining}"

        if self.attempts >= MAX_ATTEMPTS:
            self.start_block()

    def start_block(self):
        self.blocked_until = time.time() + BLOCK_SECONDS
        self.set_buttons_enabled(False)
        self.display.text = ""
        self.entered = ""
        self.status.text = "🚫 ВВОД ЗАБЛОКИРОВАН НА 2 ЧАСА"
        self.update_block_countdown()
        # Обновляем обратный отсчёт каждую секунду
        self.block_timer = Clock.schedule_interval(self.update_block_countdown, 1)

    def update_block_countdown(self, *args):
        remaining = int(self.blocked_until - time.time())

        if remaining <= 0:
            # Разблокировка ввода
            if self.block_timer:
                self.block_timer.cancel()
            self.attempts = 0
            self.attempts_label.text = "Попыток осталось: 10"
            self.status.text = "✅ ВВОД РАЗБЛОКИРОВАН"
            self.status.color = (0, 1, 0, 1)
            self.set_buttons_enabled(True)
            return

        hours = remaining // 3600
        minutes = (remaining % 3600) // 60
        seconds = remaining % 60
        self.attempts_label.text = f"⏳ Блокировка: {hours:02d}:{minutes:02d}:{seconds:02d}"


if __name__ == "__main__":
    LockerApp().run()
