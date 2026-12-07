"""Render add_steps snapshots on Tk Canvas with cancellable playback."""
from __future__ import annotations
import tkinter as tk

class TapeRenderer:
    COLORS = {"ink":"#243247", "muted":"#718096", "cell":"#FFFFFF", "edge":"#D5DBE3", "blue":"#2F6FED", "highlight":"#FFE9A8", "zero":"#C9D1DA", "red":"#D93025", "green":"#188038"}
    def __init__(self, canvas):
        self.canvas=canvas; self._after_id=None; self._result=None; self._index=0; self._interval_ms=600; self._flash_count=0; self._flash_on=False
    def draw(self, result: dict, step_index: int) -> None:
        self.canvas.delete("all")
        if self._result is not result or self._index != step_index:
            self._flash_count = 0
            self._flash_on = False
        self._result,self._index=result,step_index
        step=result["steps"][step_index]; width=result["width"]; cw=max(1,self.canvas.winfo_width()); ch=max(1,self.canvas.winfo_height())
        gap=5; cell=min(56,max(18,(cw-100-gap*(width-1))/width)); total=width*cell+(width-1)*gap; x0=max(12,(cw-total)/2); ys=[ch*.34,ch*.51,ch*.68]
        for row,(label,bits) in enumerate((("a",step["a_bits"]),("b",step["b_bits"]),("和",step["sum_bits"]))):
            y=ys[row]; self.canvas.create_text(22,y+cell/2,text=label,fill=self.COLORS["ink"],font=("Microsoft YaHei UI",12,"bold"))
            if bits is None: continue
            for i,bit in enumerate(bits):
                x1=x0+i*(cell+gap); x2=x1+cell
                if x2<=0 or x1>=cw: continue
                fill=self.COLORS["highlight"] if i==step.get("highlight") else self.COLORS["cell"]
                self.canvas.create_rectangle(x1,y,x2,y+cell,fill=fill,outline=self.COLORS["blue"] if row==2 else self.COLORS["edge"],width=2 if row==2 else 1)
                self.canvas.create_text((x1+x2)/2,y+cell/2,text="·" if bit is None else str(bit),fill=self.COLORS["ink"],font=("Consolas",max(10,int(cell*.38)),"bold"))
        carries=step.get("carry_bits")
        if carries is not None:
            for i,carry in enumerate(carries):
                x=x0+(width-1-i)*(cell+gap)+cell/2; y=ys[1]-15
                if x<0 or x>cw: continue
                if carry: self.canvas.create_line(x,y+10,x,y-2,fill=self.COLORS["blue"],width=2,arrow=tk.LAST); self.canvas.create_text(x,y-9,text="1",fill=self.COLORS["blue"],font=("Consolas",9,"bold"))
                else: self.canvas.create_oval(x-2,y-2,x+2,y+2,fill=self.COLORS["zero"],outline=self.COLORS["zero"])
        self.canvas.create_text(cw/2,24,text=step["title"],fill=self.COLORS["ink"],font=("Microsoft YaHei UI",14,"bold"))
        self.canvas.create_text(cw/2,ch-24,text=step["note"],fill=self.COLORS["muted"],font=("Microsoft YaHei UI",10),width=max(100,cw-40))
        if step_index==len(result["steps"])-1:
            self._draw_result(result)
    def _draw_result(self,result):
        c=self.canvas; cw=self.canvas.winfo_width(); ch=self.canvas.winfo_height(); ov=result["overflow"]
        color=self.COLORS["red"] if ov and self._flash_on else (self.COLORS["red"] if ov else self.COLORS["green"])
        text="溢出：C_out ⊕ C_n-1 = 1，结果不可信" if ov else f"结果：{result['result_signed']}"
        c.create_text(cw/2,ch*.84,text=text,fill=color,font=("Microsoft YaHei UI",15,"bold"))
        if ov and self._flash_count<6:
            self._flash_on=not self._flash_on; self._flash_count+=1; self._after_id=c.after(180,lambda:self.draw(result,self._index))
    def play(self,result,interval_ms=600):
        self.stop(); self._result=result; self._interval_ms=max(50,int(interval_ms)); self._index=0; self.draw(result,0); self._schedule_next()
    def _schedule_next(self):
        if self._result is None:return
        if self._index>=len(self._result["steps"])-1:self._after_id=None; return
        self._after_id=self.canvas.after(self._interval_ms,self._advance)
    def _advance(self):
        self._after_id=None
        if self._result is not None:
            self._index=min(self._index+1,len(self._result["steps"])-1); self.draw(self._result,self._index); self._schedule_next()
    def stop(self):
        if self._after_id is not None:
            try:self.canvas.after_cancel(self._after_id)
            except tk.TclError:pass
            self._after_id=None
    pause=stop
    def close(self):self.stop()
