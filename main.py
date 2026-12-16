import json
import os
import subprocess
import sys
import threading
import urllib.request
import webbrowser
from datetime import datetime, timedelta

from kivy.config import Config

Config.set("graphics", "width", "400")
Config.set("graphics", "height", "720")

from kivy.app import App
from kivy.clock import Clock
from kivy.core.clipboard import Clipboard
from kivy.core.text import LabelBase
from kivy.core.window import Window
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.screenmanager import Screen, ScreenManager, SlideTransition
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget
from kivy.utils import platform

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FONT_NAME = "ZH"
LabelBase.register(
    name=FONT_NAME,
    fn_regular=os.path.join(BASE_DIR, "fonts", "NotoSansSC-Regular.otf"),
)

BG = (0.96, 0.96, 0.96, 1)
TEXT = (0.12, 0.12, 0.12, 1)
BTN_BG = (0.86, 0.89, 0.93, 1)
BTN_BG_WARM = (0.96, 0.93, 0.84, 1)
BTN_BG_DANGER = (0.96, 0.78, 0.78, 1)
BTN_BG_MUTED = (0.82, 0.82, 0.82, 1)
BTN_BG_ACTIVE = (0.55, 0.72, 0.92, 1)
GREEN = (0.2, 0.6, 0.3, 1)
RED = (0.85, 0.2, 0.2, 1)


# ---------------- 通用工具 ----------------

def open_link(link):
    try:
        if platform == "android":
            from jnius import autoclass

            PythonActivity = autoclass("org.kivy.android.PythonActivity")
            Intent = autoclass("android.content.Intent")
            Uri = autoclass("android.net.Uri")
            intent = Intent(Intent.ACTION_VIEW, Uri.parse(link))
            intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            PythonActivity.mActivity.startActivity(intent)
            return True
        if sys.platform.startswith("win"):
            subprocess.run(["cmd", "/c", "start", "", link], shell=True)
        elif sys.platform == "darwin":
            subprocess.run(["open", link])
        else:
            webbrowser.open(link)
        return True
    except Exception:
        return False


def data_dir():
    base = None
    app = App.get_running_app()
    if app is not None:
        try:
            base = app.user_data_dir
        except Exception:
            base = None
    if not base:
        base = BASE_DIR
    try:
        os.makedirs(base, exist_ok=True)
    except Exception:
        base = BASE_DIR
    return base


def history_path():
    return os.path.join(data_dir(), "history.json")


def load_history():
    path = history_path()
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return []
    return []


def save_history(records):
    try:
        with open(history_path(), "w", encoding="utf-8") as f:
            json.dump(records, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def add_history(kind, number, result_text):
    records = load_history()
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    records = [r for r in records if not (r["kind"] == kind and r["number"] == number)]
    records.insert(0, {"kind": kind, "number": number, "result": result_text, "time": now})
    save_history(records[:100])


def format_time_str(t):
    try:
        dt = datetime.strptime(t, "%Y-%m-%d %H:%M")
        today = datetime.now().date()
        if dt.date() == today:
            return "今天 " + dt.strftime("%H:%M")
        if dt.date() == today - timedelta(days=1):
            return "昨天 " + dt.strftime("%H:%M")
        return dt.strftime("%Y-%m-%d %H:%M")
    except Exception:
        return t


def run_in_thread(func, on_done):
    def worker():
        result = func()
        Clock.schedule_once(lambda _dt: on_done(result), 0)

    threading.Thread(target=worker, daemon=True).start()


def save_text_to_phone(text):
    paths = []
    if platform == "android":
        paths.append("/sdcard/Download/id_result.txt")
        try:
            from jnius import autoclass

            activity = autoclass("org.kivy.android.PythonActivity").mActivity
            ext = activity.getExternalFilesDir(None)
            if ext is not None:
                paths.append(os.path.join(ext.getAbsolutePath(), "id_result.txt"))
        except Exception:
            pass
    paths.append(os.path.join(data_dir(), "id_result.txt"))
    last_err = ""
    for path in paths:
        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write(text)
            return (True, path, "")
        except Exception as e:
            last_err = str(e)
    return (False, "", last_err)


def calc_id_check(code17):
    if len(code17) != 17 or not code17.isdigit():
        return None
    weights = [7, 9, 10, 5, 8, 4, 2, 1, 6, 3, 7, 9, 10, 5, 8, 4, 2]
    check_map = ["1", "0", "X", "9", "8", "7", "6", "5", "4", "3", "2"]
    total = 0
    for i in range(17):
        total += int(code17[i]) * weights[i]
    return check_map[total % 11]


def is_valid_id(id18):
    if len(id18) != 18:
        return False
    if not id18[:17].isdigit():
        return False
    if not (id18[17].isdigit() or id18[17].upper() == "X"):
        return False
    return calc_id_check(id18[:17]) == id18[17].upper()


AREA_MAP = {
    "11": "北京市", "12": "天津市", "13": "河北省", "14": "山西省", "15": "内蒙古自治区",
    "21": "辽宁省", "22": "吉林省", "23": "黑龙江省",
    "31": "上海市", "32": "江苏省", "33": "浙江省", "34": "安徽省", "35": "福建省", "36": "江西省", "37": "山东省",
    "41": "河南省", "42": "湖北省", "43": "湖南省", "44": "广东省", "45": "广西壮族自治区", "46": "海南省",
    "50": "重庆市", "51": "四川省", "52": "贵州省", "53": "云南省", "54": "西藏自治区",
    "61": "陕西省", "62": "甘肃省", "63": "青海省", "64": "宁夏回族自治区", "65": "新疆维吾尔自治区",
    "71": "台湾省", "81": "香港特别行政区", "82": "澳门特别行政区",
    "4101": "河南省 郑州市",
    "410102": "河南省 郑州市 中原区",
    "410103": "河南省 郑州市 二七区",
    "410104": "河南省 郑州市 管城回族区",
    "410105": "河南省 郑州市 金水区",
    "410106": "河南省 郑州市 上街区",
    "410108": "河南省 郑州市 惠济区",
    "410122": "河南省 郑州市 中牟县",
    "410181": "河南省 郑州市 巩义市",
    "410182": "河南省 郑州市 荥阳市",
    "410183": "河南省 郑州市 新密市",
    "410184": "河南省 郑州市 新郑市",
    "410185": "河南省 郑州市 登封市",
}


def get_area_name(code):
    if code in AREA_MAP:
        return AREA_MAP[code]
    if code[:4] in AREA_MAP:
        return AREA_MAP[code[:4]]
    if code[:2] in AREA_MAP:
        return AREA_MAP[code[:2]]
    return "未知地区"


ZODIAC = ["鼠", "牛", "虎", "兔", "龙", "蛇", "马", "羊", "猴", "鸡", "狗", "猪"]


def get_constellation(month, day):
    dates = [20, 19, 21, 20, 21, 22, 23, 23, 23, 24, 23, 22]
    names = ["水瓶座", "双鱼座", "白羊座", "金牛座", "双子座", "巨蟹座", "狮子座", "处女座", "天秤座", "天蝎座", "射手座", "摩羯座"]
    if day < dates[month - 1]:
        return names[month - 1]
    return names[month % 12]


# ---------------- 界面组件 ----------------

def dim_color(color, factor=0.82):
    return (color[0] * factor, color[1] * factor, color[2] * factor, color[3])


def make_button(text, callback=None, font_size=16, height=48, bg=BTN_BG, color=TEXT):
    btn = Button(
        text=text,
        font_name=FONT_NAME,
        font_size=sp(font_size),
        color=color,
        background_normal="",
        background_down="",
        background_color=bg,
        size_hint=(1, None),
        height=dp(height),
    )
    btn.bind(on_press=lambda *_: setattr(btn, "background_color", dim_color(bg)))
    btn.bind(on_release=lambda *_: setattr(btn, "background_color", bg))
    if callback is not None:
        btn.bind(on_release=callback)
    return btn


def make_label(text="", font_size=15, color=TEXT, bold=False, halign="center"):
    lbl = Label(
        text=text,
        font_name=FONT_NAME,
        font_size=sp(font_size),
        color=color,
        bold=bold,
        halign=halign,
        valign="middle",
        size_hint_y=None,
    )
    lbl.bind(width=lambda inst, w: setattr(inst, "text_size", (w - dp(8), None)))
    lbl.bind(texture_size=lambda inst, sz: setattr(inst, "height", sz[1]))
    return lbl


def make_input(input_type="text", input_filter=None, on_text=None):
    ti = TextInput(
        font_name=FONT_NAME,
        font_size=sp(18),
        multiline=False,
        input_type=input_type,
        input_filter=input_filter,
        size_hint=(1, None),
        height=dp(48),
        padding=[dp(10), dp(10), dp(10), dp(10)],
    )
    if on_text is not None:
        ti.bind(text=on_text)
    return ti


def make_input_row(ti, clear_callback):
    row = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(48), spacing=dp(8))
    row.add_widget(ti)
    clear_btn = make_button("清空", clear_callback, font_size=13, height=48)
    clear_btn.size_hint_x = None
    clear_btn.width = dp(64)
    row.add_widget(clear_btn)
    return row


def digits_only(max_len):
    def handler(instance, value):
        digits = "".join(c for c in value if c.isdigit())[:max_len]
        if digits != value:
            instance.text = digits

    return handler


def id_chars_only(max_len):
    def handler(instance, value):
        s = "".join(c for c in value if c.isdigit() or c.upper() == "X")[:max_len]
        if s != value:
            instance.text = s

    return handler
# ---------------- 网络查询 ----------------

def fetch_area(phone):
    """返回 (标题, 内容, 是否错误, 历史记录文本)"""
    try:
        url = "https://cx.shouji.360.cn/phonearea.php?number=" + phone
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
            card_type = (d.get("card_type") or "").strip() or "无"
            if (not province or province == "未知") and (not sp or sp == "未知"):
                return ("抱歉，查询失败", "此手机号不存在", True, "此手机号不存在")
            if sp and not sp.startswith("中国"):
                sp = "中国" + sp
            content = (
                "手机号：" + phone + "\n"
                + "归属地：" + (province or "未知") + " " + (city or "未知") + "\n"
                + "运营商：" + (sp or "未知") + "\n"
                + "卡类型：" + card_type
            )
            return ("查询结果", content, False, content)
        return ("抱歉，查询失败", "此手机号不存在", True, "此手机号不存在")
    except Exception:
        msg = "网络连接异常或域名解析失败"
        return ("抱歉，查询失败", msg, True, msg)


def fetch_carrier(code):
    """返回 (标题, 内容, 是否错误, 历史记录文本)"""
    try:
        url = "https://cx.shouji.360.cn/phonearea.php?number=" + code + "00000000"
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
            sp = (d.get("sp") or "").strip()
            if not sp or sp == "未知":
                return ("查询失败", "未查到该号段运营商", True, "查询失败")
            if not sp.startswith("中国"):
                sp = "中国" + sp
            return ("查询结果", sp, False, "运营商：" + sp)
        return ("查询失败", "未查到该号段运营商", True, "查询失败")
    except Exception:
        return ("查询失败", "网络异常或解析失败", True, "查询失败")


# ---------------- 界面 ----------------

class BaseScreen(Screen):
    def make_root(self):
        root = BoxLayout(orientation="vertical", padding=dp(16), spacing=dp(10))
        self.add_widget(root)
        return root

    def add_back(self, root, target):
        root.add_widget(make_button("← 返回", lambda *_: self.goto(target), font_size=13, height=40, bg=BTN_BG_MUTED))

    def goto(self, name):
        self.manager.current = name


class HomeScreen(BaseScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = self.make_root()
        root.add_widget(Widget(size_hint_y=1))
        root.add_widget(make_label("个人工具箱", font_size=26, bold=True))
        root.add_widget(Widget(size_hint_y=0.3))
        root.add_widget(make_button("开始查询", lambda *_: self.goto("query"), font_size=20, height=64))
        root.add_widget(make_button("历史查询", lambda *_: self.goto("history"), font_size=18, height=60, bg=BTN_BG_WARM))
        root.add_widget(Widget(size_hint_y=2))


class QueryScreen(BaseScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = self.make_root()
        self.add_back(root, "home")
        root.add_widget(make_label("请选择要查询的内容", font_size=16))
        root.add_widget(make_button("关于QQ", lambda *_: self.goto("qq_menu"), font_size=18, height=60))
        root.add_widget(make_button("关于手机号", lambda *_: self.goto("phone_menu"), font_size=18, height=60))
        root.add_widget(make_button("关于身份证", lambda *_: self.goto("id_menu"), font_size=18, height=60))
        root.add_widget(Widget(size_hint_y=1))


class QQMenuScreen(BaseScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = self.make_root()
        self.add_back(root, "query")
        root.add_widget(make_label("关于QQ", font_size=18, bold=True))
        root.add_widget(make_button("查 QQ 号", lambda *_: self.open_input("qq"), font_size=18, height=60))
        root.add_widget(make_button("查 QQ 群", lambda *_: self.open_input("group"), font_size=18, height=60))
        root.add_widget(Widget(size_hint_y=1))

    def open_input(self, mode):
        self.manager.get_screen("qq_input").set_mode(mode)
        self.goto("qq_input")


class QQInputScreen(BaseScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.mode = "qq"
        root = self.make_root()
        self.add_back(root, "qq_menu")
        self.title_label = make_label("输入 QQ 号：", font_size=16)
        root.add_widget(self.title_label)
        self.input = make_input(input_type="number", input_filter="int", on_text=digits_only(10))
        root.add_widget(make_input_row(self.input, lambda *_: self.input.clear_text()))
        self.action_btn = make_button("跳转 QQ", self.do_query, font_size=16, height=54)
        root.add_widget(self.action_btn)
        root.add_widget(Widget(size_hint_y=1))

    def set_mode(self, mode):
        self.mode = mode
        self.input.text = ""
        if mode == "qq":
            self.title_label.text = "输入 QQ 号："
            self.action_btn.text = "跳转 QQ"
        else:
            self.title_label.text = "输入 QQ 群号："
            self.action_btn.text = "跳转 QQ 群"

    def do_query(self, *_args):
        val = self.input.text.strip()
        if not val.isdigit() or not (5 <= len(val) <= 10):
            tip = "请输入有效的 QQ 号（5-10 位数字）" if self.mode == "qq" else "请输入有效的 QQ 群号（5-10 位数字）"
            self.manager.show_result("提示", tip, True, "qq_input")
            return
        if self.mode == "qq":
            link = "mqqapi://card/show_pslcard?src_type=internal&source=sharecard&version=1&uin=" + val
            kind, name = "QQ号", "QQ 号"
        else:
            link = "mqqapi://card/show_pslcard?src_type=internal&version=1&uin=" + val + "&card_type=group&source=external"
            kind, name = "QQ群", "QQ 群"
        if open_link(link):
            add_history(kind, val, "已跳转 " + name + "：" + val)
        else:
            msg = "无法打开链接，请确认手机已安装 QQ"
            add_history(kind, val, msg)
            self.manager.show_result("提示", msg, True, "qq_input")


class PhoneMenuScreen(BaseScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = self.make_root()
        self.add_back(root, "query")
        root.add_widget(make_label("关于手机号", font_size=18, bold=True))
        root.add_widget(make_button("查归属地", lambda *_: self.goto("phone_area"), font_size=18, height=60))
        root.add_widget(make_button("查运营商", lambda *_: self.goto("phone_carrier"), font_size=18, height=60))
        root.add_widget(Widget(size_hint_y=1))


class PhoneAreaScreen(BaseScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = self.make_root()
        self.add_back(root, "phone_menu")
        root.add_widget(make_label("输入手机号：", font_size=16))
        self.input = make_input(input_type="number", input_filter="int", on_text=digits_only(11))
        root.add_widget(make_input_row(self.input, lambda *_: self.input.clear_text()))
        self.query_btn = make_button("查询", self.do_query, font_size=16, height=54)
        root.add_widget(self.query_btn)
        self.status = make_label("", font_size=13, color=(0.35, 0.35, 0.35, 1))
        root.add_widget(self.status)
        root.add_widget(Widget(size_hint_y=1))

    def do_query(self, *_args):
        phone = self.input.text.strip()
        if len(phone) < 11:
            msg = "手机号不足11位（当前" + str(len(phone)) + "位）"
            add_history("手机号", phone or "未知", msg)
            self.manager.show_result("抱歉，查询失败", msg, True, "phone_area")
            return
        if not phone.startswith("1"):
            msg = "手机号格式不正确，应以1开头"
            add_history("手机号", phone, msg)
            self.manager.show_result("抱歉，查询失败", msg, True, "phone_area")
            return
        self.set_busy(True)
        run_in_thread(lambda: fetch_area(phone), lambda result: self.on_done(phone, result))

    def set_busy(self, busy):
        self.query_btn.disabled = busy
        self.query_btn.text = "查询中..." if busy else "查询"
        self.status.text = "正在查询，请稍候..." if busy else ""

    def on_done(self, phone, result):
        title, content, is_error, hist_text = result
        add_history("手机号", phone, hist_text)
        self.set_busy(False)
        self.manager.show_result(title, content, is_error, "phone_area")


class PhoneCarrierScreen(BaseScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = self.make_root()
        self.add_back(root, "phone_menu")
        root.add_widget(make_label("输入前3或4位号段：", font_size=16))
        self.input = make_input(input_type="number", input_filter="int", on_text=digits_only(4))
        root.add_widget(make_input_row(self.input, lambda *_: self.input.clear_text()))
        self.query_btn = make_button("查询", self.do_query, font_size=16, height=54)
        root.add_widget(self.query_btn)
        self.status = make_label("", font_size=13, color=(0.35, 0.35, 0.35, 1))
        root.add_widget(self.status)
        root.add_widget(Widget(size_hint_y=1))

    def do_query(self, *_args):
        code = self.input.text.strip()
        if len(code) not in (3, 4):
            self.manager.show_result("查询失败", "请输入3位或4位号段", True, "phone_carrier")
            return
        self.set_busy(True)
        run_in_thread(lambda: fetch_carrier(code), lambda result: self.on_done(code, result))

    def set_busy(self, busy):
        self.query_btn.disabled = busy
        self.query_btn.text = "查询中..." if busy else "查询"
        self.status.text = "正在查询，请稍候..." if busy else ""

    def on_done(self, code, result):
        title, content, is_error, hist_text = result
        add_history("手机号", code, hist_text)
        self.set_busy(False)
        self.manager.show_result(title, content, is_error, "phone_carrier")
class IdMenuScreen(BaseScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = self.make_root()
        self.add_back(root, "query")
        root.add_widget(make_label("关于身份证", font_size=18, bold=True))
        root.add_widget(make_button("查询身份证是否合法", lambda *_: self.goto("id_check"), font_size=17, height=60))
        root.add_widget(make_button("计算校验码（最后一位）", lambda *_: self.goto("id_calc"), font_size=17, height=60))
        root.add_widget(make_button("综合查询", lambda *_: self.goto("id_comp_menu"), font_size=17, height=60))
        root.add_widget(Widget(size_hint_y=1))


class IdCheckScreen(BaseScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = self.make_root()
        self.add_back(root, "id_menu")
        root.add_widget(make_label("输入18位身份证号：", font_size=16))
        self.input = make_input(input_type="text", on_text=id_chars_only(18))
        root.add_widget(make_input_row(self.input, lambda *_: self.input.clear_text()))
        root.add_widget(make_button("查询", self.do_query, font_size=16, height=54))
        root.add_widget(Widget(size_hint_y=1))

    def do_query(self, *_args):
        idnum = self.input.text.strip().upper()
        if len(idnum) != 18:
            add_history("身份证", idnum or "未知", "此身份证不合法")
            self.manager.show_result("查询失败", "此身份证不合法", True, "id_check")
            return
        if int(idnum[6:10]) < 1900:
            add_history("身份证", idnum, "年份早于1900")
            self.manager.show_result("查询失败", "出生年份不能早于1900年", True, "id_check")
            return
        if is_valid_id(idnum):
            add_history("身份证", idnum, "此身份证合法")
            self.manager.show_result("此身份证合法", "身份证号：" + idnum, False, "id_check")
        else:
            add_history("身份证", idnum, "此身份证不合法")
            self.manager.show_result("查询失败", "此身份证不合法", True, "id_check")


class IdCalcScreen(BaseScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = self.make_root()
        self.add_back(root, "id_menu")
        root.add_widget(make_label("输入前17位身份证号：", font_size=16))
        self.input = make_input(input_type="number", input_filter="int", on_text=digits_only(17))
        root.add_widget(make_input_row(self.input, lambda *_: self.input.clear_text()))
        root.add_widget(make_button("计算", self.do_query, font_size=16, height=54))
        root.add_widget(Widget(size_hint_y=1))

    def do_query(self, *_args):
        code17 = self.input.text.strip()
        if len(code17) != 17 or not code17.isdigit():
            add_history("身份证", code17 or "未知", "此身份证无效")
            self.manager.show_result("此身份证无效！", "请确认输入了17位数字", True, "id_calc")
            return
        if int(code17[6:10]) < 1900:
            add_history("身份证", code17, "年份早于1900")
            self.manager.show_result("此身份证无效！", "出生年份不能早于1900年", True, "id_calc")
            return
        last = calc_id_check(code17)
        full = code17 + last
        add_history("身份证", full, "计算校验码：" + last)
        self.manager.show_result(
            "计算成功",
            "此身份证最后一位是" + last + "\n\n完整身份证号：\n" + full,
            False,
            back="id_calc",
            copy_text=full,
        )


class IdCompMenuScreen(BaseScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = self.make_root()
        self.add_back(root, "id_menu")
        root.add_widget(make_label("综合查询", font_size=18, bold=True))
        root.add_widget(make_button("查身份证", lambda *_: self.goto("id_comp_check"), font_size=18, height=60))
        root.add_widget(make_button("查询后四位", lambda *_: self.goto("id_comp_last14"), font_size=18, height=60))
        root.add_widget(Widget(size_hint_y=1))


class IdCompCheckScreen(BaseScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = self.make_root()
        self.add_back(root, "id_comp_menu")
        root.add_widget(make_label("输入18位身份证号：", font_size=16))
        self.input = make_input(input_type="text", on_text=id_chars_only(18))
        root.add_widget(make_input_row(self.input, lambda *_: self.input.clear_text()))
        root.add_widget(make_button("查询", self.do_query, font_size=16, height=54))
        root.add_widget(Widget(size_hint_y=1))

    def do_query(self, *_args):
        idnum = self.input.text.strip().upper()
        if len(idnum) != 18 or not is_valid_id(idnum):
            self.manager.show_result("查询结果", "身份证号不合法", True, "id_comp_menu")
            return
        year = int(idnum[6:10])
        month = int(idnum[10:12])
        day = int(idnum[12:14])
        if year < 1900:
            self.manager.show_result("查询结果", "出生年份不能早于1900年", True, "id_comp_menu")
            return

        def finish():
            area = get_area_name(idnum[:6])
            gender = "男" if int(idnum[16]) % 2 == 1 else "女"
            today = datetime.now()
            birthday_this_year = datetime(today.year, month, day)
            age = today.year - year - (1 if today < birthday_this_year else 0)
            zodiac = ZODIAC[(year - 1900) % 12]
            constellation = get_constellation(month, day)
            content = (
                "IP：" + area + "\n"
                "出生年月日：" + str(year) + "年" + str(month) + "月" + str(day) + "日\n"
                "年龄：" + str(age) + "岁\n"
                "性别：" + gender + "\n"
                "属相：" + zodiac + "\n"
                "星座：" + constellation
            )
            self.manager.show_result("查询结果", content, False, "id_comp_menu")
            add_history("身份证", idnum, content)

        self.manager.start_loading(finish)


class IdCompLast14Screen(BaseScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = self.make_root()
        self.add_back(root, "id_comp_menu")
        root.add_widget(make_label("输入前14位身份证号：", font_size=16))
        self.input = make_input(input_type="number", input_filter="int", on_text=digits_only(14))
        root.add_widget(make_input_row(self.input, lambda *_: self.input.clear_text()))
        root.add_widget(make_button("下一步", self.do_next, font_size=16, height=54))
        root.add_widget(Widget(size_hint_y=1))

    def do_next(self, *_args):
        code14 = self.input.text.strip()
        if len(code14) != 14 or not code14.isdigit():
            self.manager.show_result("查询结果", "请输入14位数字", True, "query")
            return
        if int(code14[6:10]) < 1900:
            self.manager.show_result("查询结果", "出生年份不能早于1900年", True, "query")
            return
        self.goto("id_gender")


class IdGenderScreen(BaseScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = self.make_root()
        self.add_back(root, "id_comp_last14")
        root.add_widget(make_label("选择性别：", font_size=18, bold=True))
        root.add_widget(Widget(size_hint_y=0.5))
        row = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(64), spacing=dp(16))
        row.add_widget(make_button("男", lambda *_: self.choose("男"), font_size=18, height=64))
        row.add_widget(make_button("女", lambda *_: self.choose("女"), font_size=18, height=64))
        root.add_widget(row)
        root.add_widget(Widget(size_hint_y=1))

    def choose(self, gender):
        self.manager.gender = gender
        self.goto("id_mode")


class IdModeScreen(BaseScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = self.make_root()
        self.add_back(root, "id_gender")
        root.add_widget(make_label("生成选项", font_size=18, bold=True))
        root.add_widget(make_button("生成显示完整身份证", lambda *_: self.generate(True), font_size=17, height=60))
        root.add_widget(make_button("只生成显示后四位", lambda *_: self.generate(False), font_size=17, height=60))
        root.add_widget(Widget(size_hint_y=1))

    def generate(self, show_full):
        code14 = self.manager.get_screen("id_comp_last14").input.text.strip()
        gender = self.manager.gender

        def finish():
            want_parity = 1 if gender == "男" else 0
            results = []
            for seq in range(1000):
                seq3 = str(seq).zfill(3)
                code17 = code14 + seq3
                if int(seq3[2]) % 2 == want_parity:
                    last = calc_id_check(code17)
                    full = code17 + last
                    results.append(full if show_full else full[-4:])
            if show_full:
                text = "\n".join(results)
            else:
                rows = []
                for i in range(0, len(results), 12):
                    rows.append("  ".join(results[i:i + 12]))
                text = "\n".join(rows)
            count = len(results)
            if count > 3000:
                fsize = 7
            elif count > 1500:
                fsize = 8
            elif count > 800:
                fsize = 9
            elif count > 300:
                fsize = 10
            else:
                fsize = 12
            self.manager.show_result("查询结果", text, False, "query", small_font=fsize, save_text=text)
            add_history("身份证", code14, "生成" + gender + "后四位数量：" + str(count))

        self.manager.start_loading(finish)
class LoadingScreen(BaseScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.callback = None
        self.anim_ev = None
        self.done_ev = None
        self.dots = 1
        root = self.make_root()
        root.add_widget(Widget(size_hint_y=1))
        self.label = make_label("查询中，请稍后.", font_size=20, bold=True)
        root.add_widget(self.label)
        root.add_widget(Widget(size_hint_y=1))

    def start(self, callback):
        self.stop()
        self.callback = callback
        self.dots = 1
        self.label.text = "查询中，请稍后."
        self.anim_ev = Clock.schedule_interval(self.tick, 0.5)
        self.done_ev = Clock.schedule_once(self.finish, 3.0)

    def tick(self, _dt):
        self.dots = self.dots % 3 + 1
        self.label.text = "查询中，请稍后" + "." * self.dots

    def finish(self, _dt):
        self.stop()
        cb = self.callback
        self.callback = None
        if cb:
            cb()

    def stop(self):
        if self.anim_ev is not None:
            self.anim_ev.cancel()
            self.anim_ev = None
        if self.done_ev is not None:
            self.done_ev.cancel()
            self.done_ev = None


class ResultScreen(BaseScreen):
    def show(self, title, content, is_error=False, back="query", delete_rec=None, copy_text=None, small_font=None, save_text=None):
        self.clear_widgets()
        root = self.make_root()
        root.add_widget(make_label(title, font_size=22, color=RED if is_error else GREEN, bold=True))
        if title == "查询结果":
            root.add_widget(make_label("结果仅供参考，无不良影响", font_size=11, color=RED))

        lines = content.split("\n")
        preview = "\n".join(lines[:12]) if save_text else content
        if small_font:
            fsize = small_font
        else:
            fsize = 13 if len(preview) > 60 else 19

        scroll = ScrollView(size_hint=(1, 1), do_scroll_x=False)
        scroll.add_widget(make_label(preview, font_size=fsize, halign="left"))
        root.add_widget(scroll)

        if save_text:
            root.add_widget(make_label("此页面只显示12个身份证\n若需观看所有请保存至手机文件", font_size=12))

        if copy_text:
            copy_btn = make_button("复制完整号码", None, font_size=14, height=44, bg=BTN_BG_WARM)

            def do_copy(*_args):
                Clipboard.get().text = copy_text
                copy_btn.text = "已复制"
                Clock.schedule_once(lambda _dt: setattr(copy_btn, "text", "复制完整号码"), 1.5)

            copy_btn.bind(on_release=do_copy)
            root.add_widget(copy_btn)

        btn_row = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(50), spacing=dp(8))
        btn_row.add_widget(make_button("已确认", lambda *_: self.goto(back), font_size=16, height=50))

        if save_text:
            def do_save(*_args):
                ok, path, err = save_text_to_phone(save_text)
                if ok:
                    self.manager.show_message("保存成功", "已保存到：\n" + path)
                else:
                    self.manager.show_message("保存失败", err)

            btn_row.add_widget(make_button("保存到手机", do_save, font_size=14, height=50, bg=BTN_BG_WARM))

        if delete_rec is not None:
            def do_delete(*_args):
                records = [
                    r for r in load_history()
                    if not (r["kind"] == delete_rec["kind"] and r["number"] == delete_rec["number"])
                ]
                save_history(records)
                self.goto("history")

            btn_row.add_widget(make_button("删除这条", do_delete, font_size=14, height=50, bg=BTN_BG_DANGER))

        root.add_widget(btn_row)
        self.manager.current = self.name


class HistoryScreen(BaseScreen):
    FILTERS = ["全部", "手机号", "QQ号", "QQ群", "身份证"]

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.records_shown = []
        self.current_filter = "全部"
        root = self.make_root()
        self.add_back(root, "home")

        filter_row = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(36), spacing=dp(4))
        self.filter_btns = {}
        for label in self.FILTERS:
            btn = make_button(label, None, font_size=11, height=36, bg=BTN_BG_MUTED)
            btn.size_hint_x = 1
            btn.bind(on_release=lambda _b, v=label: self.set_filter(v))
            self.filter_btns[label] = btn
            filter_row.add_widget(btn)
        root.add_widget(filter_row)

        self.search_input = TextInput(
            font_name=FONT_NAME,
            font_size=sp(15),
            multiline=False,
            hint_text="搜索记录中的号码",
            size_hint=(1, None),
            height=dp(42),
            padding=[dp(10), dp(9), dp(10), dp(9)],
        )
        self.search_input.bind(text=lambda *_a: self.refresh())
        root.add_widget(self.search_input)

        self.count_label = make_label("共 0 条记录", font_size=13, color=(0.35, 0.35, 0.35, 1))
        root.add_widget(self.count_label)

        root.add_widget(make_button("清空全部历史", self.confirm_clear, font_size=13, height=40, bg=BTN_BG_DANGER))

        self.scroll = ScrollView(size_hint=(1, 1), do_scroll_x=False)
        self.list_box = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(6), padding=[0, dp(4)])
        self.list_box.bind(minimum_height=self.list_box.setter("height"))
        self.scroll.add_widget(self.list_box)
        root.add_widget(self.scroll)

    def on_pre_enter(self, *_args):
        self.refresh()

    def set_filter(self, value):
        self.current_filter = value
        self.refresh()

    def refresh(self):
        for w in list(self.list_box.children):
            self.list_box.remove_widget(w)
        for label, btn in self.filter_btns.items():
            btn.background_color = BTN_BG_ACTIVE if label == self.current_filter else BTN_BG_MUTED

        keyword = self.search_input.text.strip()
        ftype = self.current_filter
        records = load_history()
        if ftype != "全部":
            records = [r for r in records if r["kind"] == ftype]
        if keyword:
            records = [r for r in records if keyword in r["number"]]
        self.records_shown = records
        self.count_label.text = "共 " + str(len(records)) + " 条记录"
        if not records:
            self.list_box.add_widget(make_label("未查询过", font_size=16, color=(0.4, 0.4, 0.4, 1)))
            self.list_box.height = 0
            return
        for rec in records:
            time_text = format_time_str(rec["time"])
            text = "您查询了" + rec["kind"] + "：" + rec["number"] + "（" + time_text + "）"
            btn = Button(
                text=text,
                font_name=FONT_NAME,
                font_size=sp(13),
                color=TEXT,
                halign="left",
                valign="middle",
                background_normal="",
                background_down="",
                background_color=BTN_BG,
                size_hint_y=None,
                height=dp(44),
            )
            btn.bind(width=lambda inst, w: setattr(inst, "text_size", (w - dp(24), None)))
            btn.bind(on_release=lambda _b, r=rec: self.show_detail(r))
            self.list_box.add_widget(btn)

    def show_detail(self, rec):
        content = (
            rec["kind"] + "：" + rec["number"] + "\n\n"
            + rec["result"] + "\n\n"
            + "查询时间：" + format_time_str(rec["time"])
        )
        self.manager.show_result("历史详情", content, False, back="history", delete_rec=rec)

    def confirm_clear(self, *_args):
        content = BoxLayout(orientation="vertical", padding=dp(16), spacing=dp(14))
        content.add_widget(make_label("确定清空全部历史记录吗？", font_size=16, color=(1, 1, 1, 1)))
        row = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(48), spacing=dp(12))
        popup = Popup(
            title="确认",
            title_font=FONT_NAME,
            title_size=sp(16),
            content=content,
            size_hint=(0.85, None),
            height=dp(200),
            auto_dismiss=True,
        )

        def do_clear(*_a):
            save_history([])
            popup.dismiss()
            self.refresh()

        row.add_widget(make_button("取消", lambda *_: popup.dismiss(), font_size=15, height=48))
        row.add_widget(make_button("确定", do_clear, font_size=15, height=48, bg=BTN_BG_DANGER))
        content.add_widget(row)
        popup.open()


class ToolboxManager(ScreenManager):
    gender = "男"

    def show_result(self, title, content, is_error=False, back="query", delete_rec=None, copy_text=None, small_font=None, save_text=None):
        screen = self.get_screen("result")
        screen.show(title, content, is_error=is_error, back=back, delete_rec=delete_rec, copy_text=copy_text, small_font=small_font, save_text=save_text)

    def start_loading(self, callback):
        screen = self.get_screen("loading")
        screen.start(callback)
        self.current = "loading"

    def show_message(self, title, text):
        content = BoxLayout(orientation="vertical", padding=dp(16), spacing=dp(14))
        content.add_widget(make_label(text, font_size=14, color=(1, 1, 1, 1)))
        popup = Popup(
            title=title,
            title_font=FONT_NAME,
            title_size=sp(16),
            content=content,
            size_hint=(0.85, None),
            height=dp(230),
            auto_dismiss=True,
        )
        content.add_widget(make_button("确定", lambda *_: popup.dismiss(), font_size=15, height=46))
        popup.open()


class ToolboxApp(App):
    def build(self):
        self.title = "个人工具箱"
        Window.clearcolor = BG
        Window.softinput_mode = "pan"
        sm = ToolboxManager(transition=SlideTransition(duration=0.12))
        sm.add_widget(HomeScreen(name="home"))
        sm.add_widget(QueryScreen(name="query"))
        sm.add_widget(QQMenuScreen(name="qq_menu"))
        sm.add_widget(QQInputScreen(name="qq_input"))
        sm.add_widget(PhoneMenuScreen(name="phone_menu"))
        sm.add_widget(PhoneAreaScreen(name="phone_area"))
        sm.add_widget(PhoneCarrierScreen(name="phone_carrier"))
        sm.add_widget(IdMenuScreen(name="id_menu"))
        sm.add_widget(IdCheckScreen(name="id_check"))
        sm.add_widget(IdCalcScreen(name="id_calc"))
        sm.add_widget(IdCompMenuScreen(name="id_comp_menu"))
        sm.add_widget(IdCompCheckScreen(name="id_comp_check"))
        sm.add_widget(IdCompLast14Screen(name="id_comp_last14"))
        sm.add_widget(IdGenderScreen(name="id_gender"))
        sm.add_widget(IdModeScreen(name="id_mode"))
        sm.add_widget(LoadingScreen(name="loading"))
        sm.add_widget(ResultScreen(name="result"))
        sm.add_widget(HistoryScreen(name="history"))
        sm.current = "home"
        return sm


if __name__ == "__main__":
    ToolboxApp().run()