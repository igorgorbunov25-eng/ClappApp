
import os
import time
import wave
import math
import struct

from kivy.app import App
from kivy.clock import Clock
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.core.audio import SoundLoader
from kivy.utils import platform

from jnius import autoclass

class ClapApp(App):
    def build(self):
        self.recorder = None
        self.sound = None
        self.claps = 0
        self.last_clap = 0
        self.playing = False
        self.started = False

        layout = BoxLayout(
            orientation="vertical",
            padding=30,
            spacing=20
        )

        self.label = Label(
            text="Готово!\nНажми СТАРТ",
            font_size=28
        )

        self.button = Button(
            text="СТАРТ",
            font_size=25,
            size_hint=(1, 0.3)
        )
        self.button.bind(on_press=self.start)

        layout.add_widget(self.label)
        layout.add_widget(self.button)

        return layout

    def create_sound(self):
        path = os.path.join(self.user_data_dir, "sound.wav")
        rate = 22050

        with wave.open(path, "wb") as f:
            f.setnchannels(1)
            f.setsampwidth(2)
            f.setframerate(rate)

            data = bytearray()
            for i in range(rate):
                value = int(10000 * math.sin(2 * math.pi * 750 * i / rate))
                data.extend(struct.pack("<h", value))

            f.writeframes(data)

        self.sound = SoundLoader.load(path)

    def start(self, instance):
        if self.started:
            self.stop()
            return

        if platform != "android":
            self.label.text = "Запусти приложение\nна телефоне Android"
            return

        from android.permissions import request_permissions, Permission

        self.label.text = "Разреши доступ к микрофону"

        request_permissions(
            [Permission.RECORD_AUDIO],
            self.permission_result
        )

    def permission_result(self, permissions, results):
        if not results or not results[0]:
            self.label.text = "Нужен доступ к микрофону"
            return

        try:
            self.create_sound()

            MediaRecorder = autoclass("android.media.MediaRecorder")
            self.recorder = MediaRecorder()
            self.recorder.setAudioSource(1)
            self.recorder.setOutputFormat(1)
            self.recorder.setAudioEncoder(1)
            self.recorder.setOutputFile(
                os.path.join(self.user_data_dir, "mic.3gp")
            )
            self.recorder.prepare()
            self.recorder.start()

            self.started = True
            self.button.text = "СТОП"
            self.label.text = "Слушаю хлопки!"
            Clock.schedule_interval(self.check_clap, 0.05)

        except Exception as e:
            self.label.text = "Ошибка: " + str(e)

    def check_clap(self, dt):
        if not self.started:
            return

        try:
            level = self.recorder.getMaxAmplitude()
            now = time.time()

            if level > 10000 and now - self.last_clap > 0.3:
                self.last_clap = now
                self.claps += 1

                if self.claps == 1:
                    self.label.text = "Первый хлопок!"
                elif self.claps == 2:
                    self.play_sound()
                    self.label.text = "ЛАЛАЛАЛА!"
                    self.claps = 0

                elif self.claps == 3:
                    self.stop_sound()
                    self.claps = 0

            if self.claps and now - self.last_clap > 1.2:
                self.claps = 0

        except Exception:
            self.stop()

    def play_sound(self):
        if self.sound:
            self.sound.stop()
            self.sound.play()
            self.playing = True
            Clock.schedule_once(self.stop_sound, 5)

    def stop_sound(self, dt=0):
        if self.sound:
            self.sound.stop()
        self.playing = False

    def stop(self):
        self.started = False
        self.stop_sound()

        Clock.unschedule(self.check_clap)

        if self.recorder:
            try:
                self.recorder.stop()
                self.recorder.release()
            except Exception:
                pass
            self.recorder = None

        self.button.text = "СТАРТ"
        self.label.text = "Остановлено"

    def on_stop(self):
        self.stop()

ClapApp().run()

