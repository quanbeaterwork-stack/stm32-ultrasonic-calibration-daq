import kivy
kivy.require('2.1.0')

import os
import socket
import threading
from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.image import Image
from kivy.graphics import Color, Line, Rectangle, RoundedRectangle
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.utils import get_color_from_hex
from kivy.core.audio import SoundLoader
from kivy.metrics import dp, sp 

ESP_IP = '192.168.4.1'
ESP_PORT = 80

Window.clearcolor = get_color_from_hex('#ffffff')

BLUE_PRIMARY = get_color_from_hex('#153d83')
BLUE_LIGHT = get_color_from_hex('#4a90e2')
RED_ERROR = get_color_from_hex('#d32f2f')
TEXT_COLOR = get_color_from_hex('#000000')
GRID_COLOR = get_color_from_hex('#e0e0e0')
CARD_BG_COLOR = get_color_from_hex('#f9f9f9')
CARD_BORDER_COLOR = get_color_from_hex('#e0e0e0')

class RealTimeGraphCard(BoxLayout):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.orientation = 'vertical'
        self.padding = dp(15)
        self.spacing = dp(10)
        self.data_points = []
        self.max_points = 50 
        self.max_dist = 400.0

        self.thresholds = [400, 300, 200, 100, 50] 
        self.alert_sounds = {}
        self.last_threshold = 0 
        
        for t in self.thresholds:
            sound = SoundLoader.load(f'{t}cm.wav')
            self.alert_sounds[t] = sound

        with self.canvas.before:
            Color(*CARD_BG_COLOR)
            self.rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(15)])
            Color(*CARD_BORDER_COLOR)
            self.border = Line(rounded_rectangle=(self.x, self.y, self.width, self.height, dp(15)), width=1)
        
        self.bind(pos=self._update_rect, size=self._update_rect)

        # Header
        header_box = BoxLayout(orientation='horizontal', size_hint_y=0.15)
        self.title_label = Label(text="Khoảng cách:", color=TEXT_COLOR, font_size=sp(18), bold=True, halign='left')
        self.title_label.bind(size=self.title_label.setter('text_size'))
        
        self.current_val_label = Label(text="-- cm", color=BLUE_LIGHT, font_size=sp(28), bold=True, halign='right')
        self.current_val_label.bind(size=self.current_val_label.setter('text_size'))
        
        header_box.add_widget(self.title_label)
        header_box.add_widget(self.current_val_label)
        self.add_widget(header_box)
        
        self.graph_draw_area = FloatLayout()
        self.add_widget(self.graph_draw_area)
        self.graph_draw_area.bind(size=self.draw_graph, pos=self.draw_graph)
        
        self.y_labels = []
        for val in [0, 100, 200, 300, 400]: 
            lbl = Label(text=str(val), color=TEXT_COLOR, font_size=sp(11), halign='right', size_hint=(None, None), size=(dp(30), dp(20)))
            self.graph_draw_area.add_widget(lbl)
            self.y_labels.append(lbl)
        
        self.add_widget(Label(text="Thời gian thực", color=TEXT_COLOR, font_size=sp(12), size_hint_y=0.1))

    def _update_rect(self, instance, value):
        self.rect.pos = instance.pos
        self.rect.size = instance.size
        self.border.rounded_rectangle = (instance.x, instance.y, instance.width, instance.height, dp(15))

    def add_point(self, value):
        try:
            clean_val = "".join(c for c in str(value) if c.isdigit() or c == '.')
            if not clean_val: return
            val = float(clean_val)
            
            current_threshold = 0
            for t in self.thresholds:
                if val >= t:
                    current_threshold = t
                    break
            
            if current_threshold > 0:
                self.current_val_label.text = f"Vượt {current_threshold}cm:\n{val} cm"
                self.current_val_label.color = RED_ERROR 
                
                if current_threshold != self.last_threshold:
                    if self.last_threshold in self.alert_sounds and self.alert_sounds[self.last_threshold]:
                        self.alert_sounds[self.last_threshold].stop()
                    if self.alert_sounds.get(current_threshold):
                        self.alert_sounds[current_threshold].play()
                    self.last_threshold = current_threshold
            else:
                self.current_val_label.text = f"{val} cm"
                self.current_val_label.color = BLUE_LIGHT 
                if self.last_threshold != 0:
                    if self.last_threshold in self.alert_sounds and self.alert_sounds[self.last_threshold]:
                        self.alert_sounds[self.last_threshold].stop()
                    self.last_threshold = 0
            
            self.data_points.append(val)
            if len(self.data_points) > self.max_points:
                self.data_points.pop(0)
            self.draw_graph()
        except:
            pass

    def draw_graph(self, *args):
        self.graph_draw_area.canvas.before.clear()
        pad_left, pad_right, pad_y = dp(40), dp(10), dp(10)
        gx = self.graph_draw_area.x + pad_left
        gy = self.graph_draw_area.y + pad_y
        gw = self.graph_draw_area.width - pad_left - pad_right
        gh = self.graph_draw_area.height - 2 * pad_y
        
        if gw <= 0 or gh <= 0: return

        with self.graph_draw_area.canvas.before:
            Color(1, 1, 1, 1)
            Rectangle(pos=(gx, gy), size=(gw, gh))
            
            Color(*GRID_COLOR)
            for i in range(5): 
                y_pos = gy + (i / 4.0) * gh
                Line(points=[gx, y_pos, gx + gw, y_pos], width=dp(0.5))
                lbl = self.y_labels[i]
                lbl.right = gx - dp(5)
                lbl.center_y = y_pos

            Color(0, 0, 0, 1) 
            Line(points=[gx, gy, gx, gy + gh], width=dp(1.2))
            Line(points=[gx, gy, gx + gw, gy], width=dp(1.2))
            
            if len(self.data_points) < 2: return
            
            Color(*BLUE_LIGHT)
            points = []
            x_step = gw / (self.max_points - 1)
            for i, val in enumerate(self.data_points):
                px = gx + i * x_step
                py = gy + (min(val, self.max_dist) / self.max_dist) * gh
                points.extend([px, py])
            Line(points=points, width=dp(1.5))

class MainAppLayout(BoxLayout):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.orientation = 'vertical'
        self.padding = dp(15)
        self.spacing = dp(15)

        self.header = BoxLayout(orientation='horizontal', size_hint_y=0.1, spacing=dp(10))
        logo_path = 'hcmut.png'
        if os.path.exists(logo_path):
            self.header.add_widget(Image(source=logo_path, size_hint_x=None, width=dp(45)))
            
        self.title_lbl = Label(text="Đo khoảng cách HC-SR04", color=BLUE_PRIMARY, font_size=sp(18), bold=True)
        self.header.add_widget(self.title_lbl)
        self.add_widget(self.header)

        self.graph_card = RealTimeGraphCard(size_hint_y=0.65)
        self.add_widget(self.graph_card)

        self.connection_card = BoxLayout(orientation='vertical', size_hint_y=0.25, padding=dp(15), spacing=dp(10))
        with self.connection_card.canvas.before:
            Color(*CARD_BG_COLOR)
            self.conn_rect = RoundedRectangle(pos=self.connection_card.pos, size=self.connection_card.size, radius=[dp(15)])
        self.connection_card.bind(pos=self._update_conn_bg, size=self._update_conn_bg)

        self.status_label = Label(text="Sẵn sàng kết nối.", color=TEXT_COLOR, font_size=sp(16), bold=True)
        self.connection_card.add_widget(self.status_label)

        self.btn_connect = Button(text="Kết nối", color=(1,1,1,1), font_size=sp(18), bold=True, background_color=(0,0,0,0))
        with self.btn_connect.canvas.before:
            Color(*BLUE_PRIMARY)
            self.btn_rect = RoundedRectangle(pos=self.btn_connect.pos, size=self.btn_connect.size, radius=[dp(20)])
        self.btn_connect.bind(pos=self._update_btn_bg, size=self._update_btn_bg, on_press=self.toggle_connection)
        self.connection_card.add_widget(self.btn_connect)
        self.add_widget(self.connection_card)

        self.sock = None
        self.connected = False

    def _update_conn_bg(self, instance, value):
        self.conn_rect.pos = instance.pos
        self.conn_rect.size = instance.size

    def _update_btn_bg(self, instance, value):
        self.btn_rect.pos = instance.pos
        self.btn_rect.size = instance.size

    def toggle_connection(self, instance):
        if not self.connected:
            self.status_label.text = "Đang kết nối..."
            self.btn_connect.disabled = True
            threading.Thread(target=self.receive_data, daemon=True).start()
        else:
            self.connected = False
            if self.sock: self.sock.close()
            self.status_label.text = "Đã ngắt kết nối."
            self.btn_connect.text = "Kết nối"

    def receive_data(self):
        try:
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.sock.settimeout(5)
            self.sock.connect((ESP_IP, ESP_PORT))
            self.connected = True
            Clock.schedule_once(lambda dt: self.update_ui_connected(dt), 0)
            
            buffer = "" 
            while self.connected:
                chunk = self.sock.recv(1024).decode('utf-8')
                if not chunk: break
                buffer += chunk
                while "\n" in buffer:
                    line, buffer = buffer.split("\n", 1)
                    if line.strip():
                        Clock.schedule_once(lambda dt, v=line.strip(): self.graph_card.add_point(v), 0)
        except:
            self.connected = False
            Clock.schedule_once(lambda dt: self.update_ui_error(dt), 0)

    def update_ui_connected(self, dt):
        self.status_label.text = "Đã kết nối! Đang đo..."
        self.status_label.color = BLUE_PRIMARY
        self.btn_connect.text = "Ngắt kết nối"
        self.btn_connect.disabled = False

    def update_ui_error(self, dt):
        self.status_label.text = "Lỗi kết nối! Kiểm tra WiFi."
        self.status_label.color = RED_ERROR
        self.btn_connect.text = "Thử lại"
        self.btn_connect.disabled = False

class DistanceAppLauncher(App):
    def build(self):
        return MainAppLayout()

if __name__ == '__main__':
    DistanceAppLauncher().run()