import tkinter as tk
from tkinter import filedialog, messagebox
from PIL import Image, ImageTk
import math


class ProtractorApp:
    def __init__(self, root):
        self.root = root
        self.root.title("柳柳牌超级无敌牛的量角器")
        self.root.geometry("1000x700")

        # 基础变量
        self.original_image = None
        self.display_image = None
        self.photo = None
        self.canvas_width = 800
        self.canvas_height = 600
        self.points = []  # (原始x, 原始y, 显示x, 显示y)
        self.scale_factor = 1.0
        self.scale_step = 0.1
        self.image_offset_x = 0
        self.image_offset_y = 0

        # 平移相关（右键平移）
        self.is_dragging = False
        self.drag_start_x = 0
        self.drag_start_y = 0

        # 性能优化：缓存测量标记ID
        self.mark_ids = {"points": [], "lines": [], "angle": None, "angle_text": None}

        # 创建UI
        self.create_widgets()
        # 预加载空白图片
        self._create_blank_image()

    def _create_blank_image(self):
        """创建空白图片，避免无图片时渲染异常"""
        blank = Image.new("RGB", (self.canvas_width, self.canvas_height), "white")
        self.blank_photo = ImageTk.PhotoImage(blank)
        self.canvas.create_image(0, 0, anchor=tk.NW, image=self.blank_photo, tags="image")

    def create_widgets(self):
        # 顶部按钮区
        button_frame = tk.Frame(self.root)
        button_frame.pack(pady=10, fill=tk.X)

        # 按钮
        upload_btn = tk.Button(button_frame, text="上传图片", command=self.upload_image, font=("Arial", 12))
        upload_btn.grid(row=0, column=0, padx=10)

        reset_btn = tk.Button(button_frame, text="重置测量", command=self.reset_measurement, font=("Arial", 12))
        reset_btn.grid(row=0, column=1, padx=10)

        # 状态显示
        self.scale_label = tk.Label(button_frame, text="缩放比例: 100%", font=("Arial", 12))
        self.scale_label.grid(row=0, column=2, padx=20)

        self.angle_label = tk.Label(button_frame, text="当前角度: --°", font=("Arial", 14))
        self.angle_label.grid(row=0, column=3, padx=20)

        # 操作提示
        tip_label = tk.Label(
            button_frame,
            text="操作提示: 左键点击选点测量 | 右键拖拽平移 | Ctrl+滚轮缩放",
            font=("Arial", 10), fg="gray"
        )
        tip_label.grid(row=0, column=4, padx=10)

        # 画布
        self.canvas = tk.Canvas(self.root, width=self.canvas_width, height=self.canvas_height, bg="white")
        self.canvas.pack(pady=10)

        # 事件绑定
        self.canvas.bind("<Button-1>", self.on_left_click)
        self.canvas.bind("<Button-3>", self.on_right_click)
        self.canvas.bind("<B3-Motion>", self.on_right_drag)
        self.canvas.bind("<ButtonRelease-3>", self.on_drag_release)
        self.canvas.bind("<MouseWheel>", self.on_mouse_wheel)
        self.canvas.bind("<Button-4>", self.on_mouse_wheel)
        self.canvas.bind("<Button-5>", self.on_mouse_wheel)

        self.canvas.configure(highlightthickness=0)

    def upload_image(self):
        """上传图片"""
        file_path = filedialog.askopenfilename(
            filetypes=[("图片文件", "*.png *.jpg *.jpeg *.bmp *.gif")],
            title="选择图片"
        )
        if not file_path:
            return

        try:
            self.root.update_idletasks()
            self.original_image = Image.open(file_path)

            # 重置所有参数
            self.scale_factor = 1.0
            self.image_offset_x = 0
            self.image_offset_y = 0
            self.reset_measurement()

            self.update_display_image(force_redraw=False)
        except Exception as e:
            messagebox.showerror("错误", f"图片加载失败: {str(e)}")

    def update_display_image(self, force_redraw=True):
        """更新图片显示"""
        if self.original_image is None:
            return

        new_width = int(self.original_image.width * self.scale_factor)
        new_height = int(self.original_image.height * self.scale_factor)

        # 兼容低版本Pillow
        try:
            self.display_image = self.original_image.resize((new_width, new_height), Image.Resampling.LANCZOS)
        except AttributeError:
            self.display_image = self.original_image.resize((new_width, new_height), Image.ANTIALIAS)

        self.photo = ImageTk.PhotoImage(self.display_image)

        if force_redraw:
            self.canvas.delete("image")
            self.canvas.create_image(
                self.image_offset_x, self.image_offset_y,
                anchor=tk.NW, image=self.photo, tags="image"
            )

        self.scale_label.config(text=f"缩放比例: {int(self.scale_factor * 100)}%")

    def reset_measurement(self):
        """彻底重置所有测量标记（核心修复点）"""
        # 1. 批量删除画布上所有测量相关元素（按tag精准删除，避免残留）
        self.canvas.delete("point")  # 红色测量点
        self.canvas.delete("line")  # 蓝/绿色测量线
        self.canvas.delete("angle")  # 红色角度弧线
        self.canvas.delete("angle_text")  # 角度文字

        # 2. 清空标记ID缓存（避免旧ID干扰）
        self.mark_ids = {"points": [], "lines": [], "angle": None, "angle_text": None}

        # 3. 清空测量点列表
        self.points = []

        # 4. 重置角度显示
        self.angle_label.config(text="当前角度: --°")

        # 5. 强制画布刷新（确保删除生效）
        self.canvas.update_idletasks()

    def on_left_click(self, event):
        """左键选点测量"""
        if self.original_image is None:
            messagebox.showwarning("提示", "请先上传图片！")
            return

        # 计算坐标
        display_x = event.x
        display_y = event.y
        relative_x = display_x - self.image_offset_x
        relative_y = display_y - self.image_offset_y
        original_x = relative_x / self.scale_factor
        original_y = relative_y / self.scale_factor

        # 存储坐标
        self.points.append((original_x, original_y, display_x, display_y))

        # 绘制选点
        point_id = self.canvas.create_oval(
            display_x - 3, display_y - 3, display_x + 3, display_y + 3,
            fill="red", tags="point"  # 标记tag为point，方便重置时删除
        )
        self.mark_ids["points"].append(point_id)

        # 选点逻辑
        if len(self.points) == 1:
            self.angle_label.config(text="当前角度: --° （已选顶点，选择第一条边的点）")
        elif len(self.points) == 2:
            # 绘制第一条线（标记tag为line）
            line_id = self.canvas.create_line(
                self.points[0][2], self.points[0][3],
                self.points[1][2], self.points[1][3],
                fill="blue", width=2, tags="line"
            )
            self.mark_ids["lines"].append(line_id)
            self.angle_label.config(text="当前角度: --° （已选第一条边，选择第二条边的点）")
        elif len(self.points) == 3:
            # 绘制第二条线（标记tag为line）
            line_id = self.canvas.create_line(
                self.points[0][2], self.points[0][3],
                self.points[2][2], self.points[2][3],
                fill="green", width=2, tags="line"
            )
            self.mark_ids["lines"].append(line_id)

            # 计算角度
            angle = self.calculate_angle()
            self.angle_label.config(text=f"当前角度: {angle:.1f}°")

            # 绘制角度标注（标记对应tag）
            self.draw_angle_annotation(angle)

            # 重置点列表
            self.points = []

    def on_right_click(self, event):
        """右键平移开始"""
        if self.original_image is None:
            return
        self.is_dragging = True
        self.drag_start_x = event.x
        self.drag_start_y = event.y

    def on_right_drag(self, event):
        """右键拖拽平移"""
        if not self.is_dragging or self.original_image is None:
            return

        delta_x = event.x - self.drag_start_x
        delta_y = event.y - self.drag_start_y
        self.image_offset_x += delta_x
        self.image_offset_y += delta_y
        self.drag_start_x = event.x
        self.drag_start_y = event.y

        self.canvas.coords("image", self.image_offset_x, self.image_offset_y)
        self.redraw_measurement_marks(defer=False)

    def on_drag_release(self, event):
        """结束平移"""
        self.is_dragging = False

    def calculate_angle(self):
        """计算角度"""
        (x0, y0, _, _), (x1, y1, _, _), (x2, y2, _, _) = self.points

        dx1, dy1 = x1 - x0, y1 - y0
        dx2, dy2 = x2 - x0, y2 - y0

        dot = dx1 * dx2 + dy1 * dy2
        mag1 = math.hypot(dx1, dy1)
        mag2 = math.hypot(dx2, dy2)

        if mag1 == 0 or mag2 == 0:
            return 0.0

        cos_angle = max(min(dot / (mag1 * mag2), 1.0), -1.0)
        return math.degrees(math.acos(cos_angle))

    def draw_angle_annotation(self, angle):
        """绘制角度标注（添加tag）"""
        (_, _, x0, y0), (_, _, x1, y1), (_, _, x2, y2) = self.points

        radius = 30
        start_angle = self.get_angle_from_origin(x0, y0, x1, y1)
        extent_angle = self.get_angle_from_origin(x0, y0, x2, y2) - start_angle

        # 绘制弧线（标记tag为angle）
        self.mark_ids["angle"] = self.canvas.create_arc(
            x0 - radius, y0 - radius, x0 + radius, y0 + radius,
            start=start_angle, extent=extent_angle,
            style=tk.ARC, outline="red", width=2, tags="angle"
        )

        # 绘制角度文字（标记tag为angle_text）
        self.mark_ids["angle_text"] = self.canvas.create_text(
            x0 + 20, y0 - 20,
            text=f"{angle:.1f}°",
            fill="red", font=("Arial", 12, "bold"), tags="angle_text"
        )

    def get_angle_from_origin(self, x0, y0, x, y):
        """计算相对角度"""
        dx, dy = x - x0, y - y0
        angle = math.degrees(math.atan2(dy, dx))
        return angle if angle >= 0 else angle + 360

    def on_mouse_wheel(self, event):
        """Ctrl+滚轮缩放"""
        if not (event.state & 0x4) or self.original_image is None:
            return

        mouse_x, mouse_y = event.x, event.y
        old_scale = self.scale_factor

        if event.delta > 0 or event.num == 4:
            self.scale_factor = min(self.scale_factor + self.scale_step, 5.0)
        elif event.delta < 0 or event.num == 5:
            self.scale_factor = max(self.scale_factor - self.scale_step, 0.2)

        if abs(self.scale_factor - old_scale) > 1e-6:
            self.image_offset_x = mouse_x - (mouse_x - self.image_offset_x) * (self.scale_factor / old_scale)
            self.image_offset_y = mouse_y - (mouse_y - self.image_offset_y) * (self.scale_factor / old_scale)

            self.update_display_image(force_redraw=True)
            self.root.after(50, self.redraw_measurement_marks, True)

    def redraw_measurement_marks(self, defer=True):
        """重绘测量标记"""
        if not self.mark_ids["points"]:
            return

        # 更新点坐标
        for i, (orig_x, orig_y, _, _) in enumerate(self.points[:len(self.mark_ids["points"])]):
            new_x = self.image_offset_x + orig_x * self.scale_factor
            new_y = self.image_offset_y + orig_y * self.scale_factor
            self.canvas.coords(
                self.mark_ids["points"][i],
                new_x - 3, new_y - 3, new_x + 3, new_y + 3
            )
            if i < len(self.points):
                self.points[i] = (orig_x, orig_y, new_x, new_y)

        # 更新线坐标
        if len(self.mark_ids["lines"]) >= 1 and len(self.points) >= 2:
            self.canvas.coords(
                self.mark_ids["lines"][0],
                self.points[0][2], self.points[0][3],
                self.points[1][2], self.points[1][3]
            )
        if len(self.mark_ids["lines"]) >= 2 and len(self.points) >= 3:
            self.canvas.coords(
                self.mark_ids["lines"][1],
                self.points[0][2], self.points[0][3],
                self.points[2][2], self.points[2][3]
            )

        # 更新角度标注
        if self.mark_ids["angle"] and self.mark_ids["angle_text"]:
            (_, _, x0, y0), (_, _, x1, y1), (_, _, x2, y2) = self.points[:3]
            start_angle = self.get_angle_from_origin(x0, y0, x1, y1)
            extent_angle = self.get_angle_from_origin(x0, y0, x2, y2) - start_angle

            self.canvas.itemconfig(
                self.mark_ids["angle"],
                start=start_angle, extent=extent_angle
            )
            self.canvas.coords(
                self.mark_ids["angle_text"],
                x0 + 20, y0 - 20
            )


if __name__ == "__main__":
    try:
        from PIL import Image, ImageTk
    except ImportError:
        import subprocess
        import sys

        subprocess.check_call([sys.executable, "-m", "pip", "install", "Pillow"])
        from PIL import Image, ImageTk

    root = tk.Tk()
    root.update_idletasks()
    app = ProtractorApp(root)
    root.mainloop()