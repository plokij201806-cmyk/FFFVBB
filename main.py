from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.button import Button
from kivy.uix.screenmanager import ScreenManager, Screen
from kivy.core.clipboard import Clipboard
import urllib.request
import json
import re

# Android 跳转
try:
    from jnius import autoclass
    Intent = autoclass('android.content.Intent')
    Uri = autoclass('android.net.Uri')
    PythonActivity = autoclass('org.kivy.android.PythonActivity')
    HAS_ANDROID = True
except Exception:
    HAS_ANDROID = False

    class Intent:
        ACTION_VIEW = "android.intent.action.VIEW"

    class Uri:
        @staticmethod
        def parse(s):
            return s

    class PythonActivity:
        @staticmethod
        def getActivity():
            return None


def open_link(link: str):
    if HAS_ANDROID and PythonActivity.getActivity() is not None:
        try:
            intent = Intent(Intent.ACTION_VIEW, Uri.parse(link))
            PythonActivity.getActivity().startActivity(intent)
            return
        except Exception:
            pass
    # 非安卓或跳转失败时用浏览器兜底
    try:
        import webbrowser
        webbrowser.open(link)
    except Exception:
        pass


class MainScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        layout = BoxLayout(orientation='vertical', padding=20, spacing=12)

        # ---- 手机号 ----
        layout.add_widget(Label(text="输入手机号：", font_size='18sp'))
        self.phone_input = TextInput(
            multiline=False,
            input_filter='int',
            input_type='number',
            font_size='18sp',
            size_hint=(1, None),
            height='45dp',
            hint_text="11位手机号"
        )
        self.phone_input.bind(text=self.limit_phone)
        layout.add_widget(self.phone_input)

        self.phone_btn = Button(text="查询", font_size='18sp', size_hint=(1, None), height='45dp')
        self.phone_btn.bind(on_press=self.query_phone)
        layout.add_widget(self.phone_btn)

        # ---- QQ号 ----
        layout.add_widget(Label(text="输入 QQ 号：", font_size='18sp'))
        self.qq_input = TextInput(
            multiline=False,
            input_filter='int',
            input_type='number',
            font_size='18sp',
            size_hint=(1, None),
            height='45dp',
            hint_text="5-10位QQ号"
        )
        self.qq_input.bind(text=self.limit_qq)
        layout.add_widget(self.qq_input)

        self.qq_btn = Button(text="跳转 QQ", font_size='18sp', size_hint=(1, None), height='45dp')
        self.qq_btn.bind(on_press=self.query_qq)
        layout.add_widget(self.qq_btn)

        # ---- QQ群 ----
        layout.add_widget(Label(text="输入 QQ 群号：", font_size='18sp'))
        self.group_input = TextInput(
            multiline=False,
            input_filter='int',
            input_type='number',
            font_size='18sp',
            size_hint=(1, None),
            height='45dp',
            hint_text="5-10位群号"
        )
        self.group_input.bind(text=self.limit_group)
        layout.add_widget(self.group_input)

        self.group_btn = Button(text="跳转 QQ 群", font_size='18sp', size_hint=(1, None), height='45dp')
        self.group_btn.bind(on_press=self.query_group)
        layout.add_widget(self.group_btn)

        # ---- 结果显示 ----
        self.result_label = Label(
            text="",
            font_size='16sp',
            halign='center',
            valign='middle',
            size_hint=(1, None),
            height='120dp',
            color=(0.2, 0.7, 0.2, 1)
        )
        layout.add_widget(self.result_label)

        self.confirm_btn = Button(text="已确认", font_size='16sp', size_hint=(1, None), height='40dp')
        self.confirm_btn.bind(on_press=self.clear_result)
        self.confirm_btn.disabled = True
        self.confirm_btn.opacity = 0
        layout.add_widget(self.confirm_btn)

        self.add_widget(layout)

    def limit_phone(self, instance, value):
        if len(value) > 11:
            instance.text = value[:11]

    def limit_qq(self, instance, value):
        if len(value) > 10:
            instance.text = value[:10]

    def limit_group(self, instance, value):
        if len(value) > 10:
            instance.text = value[:10]

    def show_result(self, text, is_error=False):
        self.result_label.text = text
        self.result_label.color = (0.8, 0.1, 0.1, 1) if is_error else (0.2, 0.7, 0.2, 1)
        self.confirm_btn.disabled = False
        self.confirm_btn.opacity = 1

    def clear_result(self, instance):
        self.result_label.text = ""
        self.confirm_btn.disabled = True
        self.confirm_btn.opacity = 0

    # ---- 手机号查询 ----
    def query_phone(self, instance):
        phone = self.phone_input.text.strip()
        if len(phone) < 11:
            self.show_result(f"抱歉，查询失败\n手机号不足11位（当前{len(phone)}位）", True)
            return
        if not phone.startswith("1"):
            self.show_result("抱歉，查询失败\n手机号格式不正确，应以1开头", True)
            return

        try:
            url = f"https://cx.shouji.360.cn/phonearea.php?number={phone}"
            req = urllib.request.Request(
                url,
                headers={
                    "User-Agent": "Mozilla/5.0 (Linux; Android 10)",
                    "Accept": "application/json, text/plain, */*",
                },
            )
            with urllib.request.urlopen(req, timeout=10) as resp:
                data = json.loads(resp.read().decode("utf-8"))

            if data.get("code") == 0:
                d = data.get("data") or {}
                province = (d.get("province") or "").strip()
                city = (d.get("city") or "").strip()
                sp = (d.get("sp") or "").strip()

                if (not province or province == "未知") and (not sp or sp == "未知"):
                    self.show_result("抱歉，查询失败\n此手机号不存在", True)
                else:
                    if sp and not sp.startswith("中国"):
                        sp = f"中国{sp}"
                    self.show_result(
                        f"查询结果\n手机号：{phone}\n归属地：{province or '未知'} {city or '未知'}\n运营商：{sp or '未知'}",
                        False
                    )
            else:
                self.show_result("抱歉，查询失败\n此手机号不存在", True)
        except Exception:
            self.show_result("抱歉，查询失败\n网络连接异常或域名解析失败", True)

    # ---- QQ跳转 ----
    def query_qq(self, instance):
        qq = self.qq_input.text.strip()
        if not qq.isdigit() or not (5 <= len(qq) <= 10):
            self.show_result("提示\n请输入有效的 QQ 号（5-10 位数字）", True)
            return
        link = f"mqqapi://card/show_pslcard?src_type=internal&source=sharecard&version=1&uin={qq}"
        open_link(link)

    # ---- QQ群跳转 ----
    def query_group(self, instance):
        gid = self.group_input.text.strip()
        if not gid.isdigit() or not (5 <= len(gid) <= 10):
            self.show_result("提示\n请输入有效的 QQ 群号（5-10 位数字）", True)
            return
        link = f"mqqapi://card/show_pslcard?src_type=internal&version=1&uin={gid}&card_type=group&source=external"
        open_link(link)


class MyToolsApp(App):
    def build(self):
        sm = ScreenManager()
        sm.add_widget(MainScreen(name='main'))
        return sm


if __name__ == '__main__':
    MyToolsApp().run()