import time 
import EventManager

from PyQt5 import QtGui
from PyQt5.QtCore import Qt, QRectF, QSize, QSizeF
from PyQt5.QtGui import QPixmap, QTransform, QPainter, QImage
from PyQt5.QtWidgets import QGraphicsItem, QWidget, QStyleOptionGraphicsItem

class PatpatPlugin:
    patpatFrameSize = {
        'w': 107,
        'h': 112
    }
    patpatSquishFactor = {
        0: 1,
        1: 0.9,
        2: 0.7,
        3: 0.9,
        4: 1,
    }
    
    def __init__(self):
        EventManager.INSTANCE.register_listener(
            EventManager.Events.COMPANION_WINDOW_MOUSE_DOUBLE_CLICK, self.pat
        )
        
        EventManager.INSTANCE.register_listener(
            EventManager.Events.COMPANION_WINDOW_RENDER_PRE, self.squishImage
        )
        
        EventManager.INSTANCE.register_listener(
            EventManager.Events.COMPANION_WINDOW_RENDER_POST, self.drawPat
        )
        
        EventManager.INSTANCE.register_listener(
            EventManager.Events.COMPANION_WINDOW_TICK, self.tick
        )
        
        self.img = QPixmap()
        self.img.load('/opt/waifucompanion/plugins/patpat/patpat.png', "PNG")
        
        self.shouldPat = False
        self.frame = 0
    
        self.lastPatTime = 0
    
    # The extention proceeds to generate the patpat first frame after the 
    def pat(self, companion_window, event):
        if not self.shouldPat:
            self.shouldPat = True
    
    def squishImage(self, sender, painter, option, widget):
        if not self.shouldPat:
            return
        
        # Backup image
        self.original_image = sender.waifu
        width = self.original_image.width()
        height = self.original_image.height()

        # Get squish factor (0.0–1.0)
        squish_factor = self.patpatSquishFactor.get(self.frame % 5, 1.0)

        # Calculate new height
        new_height = int(height * squish_factor)
        void_space = height - new_height

        # 1) Squish vertically
        squished = self.original_image.scaled(
            width,
            new_height,
            Qt.IgnoreAspectRatio,
            Qt.SmoothTransformation
        )

        # 2) Create fused canvas
        fused = QPixmap(width, height)
        fused.fill(Qt.transparent)

        # 3) Paint OFF-SCREEN
        p = QPainter(fused)
        p.drawPixmap(0, void_space, squished)
        p.end()

        # 4) Replace waifu
        sender.waifu = fused
        
    # Draws the patpat image on the companion window after the companion window has rendered its content so that the patpat image is on top of the companion window content
    def drawPat(self, sender, painter, option, widget):
        if not self.shouldPat:
            return
        
        flip: bool = sender.companion_model.should_flip()
        img_to_draw = self.img
        
        bb = sender.boundingRect()
        if flip:
            bb.setSize(QSizeF(bb.width() * 0.7, bb.height() * 0.7))
            bb = bb.translated(-10, -30)
        else:
            bb.setSize(QSizeF(bb.width() * 0.7, bb.height() * 0.7))
            bb = bb.translated(bb.width() - 90, -30)
            img_to_draw = self.img.transformed(QTransform().scale(-1, 1), Qt.FastTransformation)
                
        painter.drawPixmap(
            bb,
            img_to_draw,
            QRectF((self.frame % 5) * self.patpatFrameSize['w'], 0, self.patpatFrameSize['w'], self.patpatFrameSize['h']),
        )
        
        # Restore original image
        sender.waifu = self.original_image
    
    def tick(self, sender):
        if not self.shouldPat:
            return
        
        # 100 is the time in ms between each frame, 10**6 is to convert it to ns since time.time_ns() returns time in ns
        if self.lastPatTime + (100) * 10 ** 6 < time.time_ns():
            self.incrementFrame()
            self.lastPatTime = time.time_ns()
            sender.repaint()
    
    def incrementFrame(self):
        self.frame += 1
        if self.frame >= 10:
            self.frame = 0
            self.shouldPat = False