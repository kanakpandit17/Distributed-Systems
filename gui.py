import tkinter as tk
from tkinter import colorchooser
import threading
from config import *
from node import Node


class CollaborativeCanvasGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Distributed Collaborative Canvas")

        self.node = Node()

        self.canvas_size = CANVAS_SIZE
        self.cell_size = 30
        self.selected_color = (0, 0, 0)

        self.create_widgets()

        # ---------- SAFE DELIVER HOOK ----------
        original_deliver = self.node.rm.deliver

        def gui_safe_deliver(data):
            original_deliver(data)
            self.root.after(0, self.refresh_canvas)

        self.node.rm.deliver = gui_safe_deliver

        # ---------- SAFE LEADER HOOK ----------
        original_leader_cb = self.node.on_leader_elected

        def gui_safe_leader_cb(leader_id):
            original_leader_cb(leader_id)
            self.root.after(0, lambda: self.status_label.config(
                text=f"Node: {self.node.node_id[:8]} | Leader: {leader_id[:8]}"
            ))

        self.node.on_leader_elected = gui_safe_leader_cb
        self.node.election.on_leader_elected = gui_safe_leader_cb

        # ---------- START NODE ----------
        threading.Thread(target=self.node.start, daemon=True).start()

        self.update_status()
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

    # ---------------------------------------------------

    def create_widgets(self):
        frame_top = tk.Frame(self.root)
        frame_top.pack(fill=tk.X, padx=5, pady=5)

        self.status_label = tk.Label(frame_top, text="Initializing...")
        self.status_label.pack(side=tk.LEFT)

        btn_color = tk.Button(frame_top, text="Pick Color", command=self.pick_color)
        btn_color.pack(side=tk.RIGHT)

        self.canvas = tk.Canvas(
            self.root,
            width=self.canvas_size * self.cell_size,
            height=self.canvas_size * self.cell_size,
            bg="white"
        )
        self.canvas.pack(padx=10, pady=10)
        self.canvas.bind("<Button-1>", self.on_click)

        self.rects = {}
        for x in range(self.canvas_size):
            for y in range(self.canvas_size):
                x1, y1 = x * self.cell_size, y * self.cell_size
                x2, y2 = x1 + self.cell_size, y1 + self.cell_size
                rect = self.canvas.create_rectangle(x1, y1, x2, y2, fill="white", outline="gray")
                self.rects[(x, y)] = rect

    # ---------------------------------------------------

    def pick_color(self):
        color = colorchooser.askcolor()[0]
        if color:
            self.selected_color = tuple(map(int, color))

    def on_click(self, event):
        x = int(event.x / self.cell_size)
        y = int(event.y / self.cell_size)

        if 0 <= x < self.canvas_size and 0 <= y < self.canvas_size:
            print(f"[GUI] Request {x},{y} -> {self.selected_color}")
            if not self.node.request_pixel_update(x, y, self.selected_color):
                self.flash_message("Update failed")

    def refresh_canvas(self):
        grid = self.node.canvas.get_state()["grid"]
        for x in range(self.canvas_size):
            for y in range(self.canvas_size):
                r, g, b = grid[x][y]
                color_hex = f'#{r:02x}{g:02x}{b:02x}'
                self.canvas.itemconfig(self.rects[(x, y)], fill=color_hex)

    def flash_message(self, msg):
        print("[GUI]", msg)

    def update_status(self):
        peers = len(self.node.peers)
        role = "LEADER" if self.node.leader_id == self.node.node_id else "FOLLOWER"
        leader = self.node.leader_id[:8] if self.node.leader_id else "None"

        self.status_label.config(
            text=f"ID: {self.node.node_id[:5]}.. | Role: {role} | Leader: {leader} | Peers: {peers}"
        )
        self.root.after(1000, self.update_status)

    def on_close(self):
        print("[GUI] Closing...")
        self.node.stop()
        self.root.destroy()


# ---------------------------------------------------

if __name__ == "__main__":
    root = tk.Tk()
    app = CollaborativeCanvasGUI(root)
    root.mainloop()
