import tkinter as tk
from tkinter import ttk, messagebox
from IfaceConfig import set_iface  

try:
    from scapy.all import get_working_ifaces
except Exception as e:
    get_working_ifaces = None

class PlayerMonitorTab:
    def __init__(self, parent):
        self.parent = parent
        self.iface_map = {}
        self.iface_displayname = []
        self.iface_list = self._create_iface_list()
        self._create_widgets()
    
    def _create_widgets(self):
        top_frame = ttk.Frame(self.parent)
        top_frame.pack(fill='both', expand=True, padx=10, pady=10)
        
        name_frame = ttk.LabelFrame(top_frame, text="設定", padding=10)
        name_frame.pack(fill='x', pady=(0, 10))
        
        ttk.Label(name_frame, text="請選擇網卡介面：").pack(anchor='w')
        self.iface_var = tk.StringVar()
        self.iface_combo = ttk.Combobox(
            name_frame,
            textvariable=self.iface_var,
            values=self.iface_displayname,
            state='readonly'
        )
        self.iface_combo.pack(fill='x', pady=(5, 10))
        if self.iface_displayname:
            self.iface_combo.current(0)
        ttk.Button(name_frame, text="確定", command=self._set_character_name)\
            .pack(anchor='e')

    def _create_iface_list(self):
        """取得所有網卡並加入下拉選單"""
        iface_names = []
        if get_working_ifaces is None:
            messagebox.showwarning("Scapy 未就緒", "無法匯入 scapy，僅示範 UI。")
            return []
        try:
            for iface in get_working_ifaces():
                name = getattr(iface, "name", "unknown")
                desc = getattr(iface, "description", "")
                guid = getattr(iface, "guid", None)
                print(f"{name} | {desc} | {guid}")
                iface_names.append(name)
                # Windows 下才會用到 NPF 裝置名稱；其他平台略過
                if guid:
                    guid_str = str(guid).strip("{}")
                    self.iface_map[name] = "\\Device\\NPF_{" + guid_str+"}"
                else:
                    # 非 Windows 或無 guid，直接存 name (供後續自訂邏輯使用)
                    self.iface_map[name] = name
        except Exception as e:
            messagebox.showerror("介面取得失敗", f"取得網卡介面時發生錯誤：\n{e}")
        self.iface_displayname = iface_names
        return iface_names

    def _set_character_name(self):
        """按下開始監控後要做的事（先簡單示範）"""
        sel = self.iface_var.get()
        if not sel:
            messagebox.showinfo("提醒", "請先選擇網卡介面")
            return
        mapped = self.iface_map.get(sel, sel)
        messagebox.showinfo("開始監控", f"將使用介面：{sel}\n對應裝置：{mapped}")
        set_iface(mapped)

        self.parent.winfo_toplevel().destroy()

def main():
    root = tk.Tk()
    root.title("網卡設定")
    root.geometry("520x240")

    notebook = ttk.Notebook(root)
    notebook.pack(fill='both', expand=True)

    tab_frame = ttk.Frame(notebook)
    notebook.add(tab_frame, text="網卡選擇")

    PlayerMonitorTab(tab_frame)

    root.mainloop()

if __name__ == "__main__":
    main()
