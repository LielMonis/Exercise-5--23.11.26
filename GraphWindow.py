from PySide6.QtWidgets import (
    QApplication, QWidget, QLabel, QComboBox, QPushButton, QFrame,
    QVBoxLayout, QHBoxLayout,
)
from PySide6.QtCore import Qt

from matplotlib.figure import Figure
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg, NavigationToolbar2QT

import os
from pathlib import Path

PLOT_BACKGROUND_COLOR = '#ffffff'
PLOT_TEXT_COLOR = '#1f2a44'
PLOT_GRID_COLOR = '#d5dbe6'

CSV_FILE_PATH = Path(__file__).parent / 'heat_transfer_results.csv'   # הקובץ יישמר בתיקיית הפרויקט

class GraphWindow(QWidget):

    def __init__(self, main_window):
        super().__init__()
        self.main_window = main_window   # הפניה לקובץ הראשי לקריאה ושימוש במידע שבו
        self.setupUI()

    def setupUI(self):
        self.setWindowTitle('Heat Transfer- Graphs')
        self.setMinimumSize(760, 560)

        # ---------- Title ----------
        self.title_label = QLabel('Temperature Graphs')
        self.title_label.setObjectName('titleLabel')
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # ---------- Controls row: body choice + buttons ----------
        self.body_choice_label = QLabel('Body to plot:')

        self.body_choice_combo_box = QComboBox()
        self.body_choice_combo_box.addItems(['Body 1', 'Body 2', 'Both bodies'])
        self.body_choice_combo_box.setMinimumWidth(150)

        self.plot_button = QPushButton('Plot')
        self.plot_button.setObjectName('plotButton')

        self.clear_button = QPushButton('Clear')

        self.export_csv_button = QPushButton('Export to CSV')
        self.message_label = QLabel('')

        controls_row = QHBoxLayout()
        controls_row.setSpacing(10)
        controls_row.addWidget(self.body_choice_label)
        controls_row.addWidget(self.body_choice_combo_box)
        controls_row.addWidget(self.plot_button)
        controls_row.addWidget(self.clear_button)
        controls_row.addWidget(self.message_label)
        controls_row.addStretch()
        controls_row.addWidget(self.export_csv_button)

        # ---------- Plot area (empty matplotlib figure) ----------
        self.plot_figure = Figure(facecolor=PLOT_BACKGROUND_COLOR, layout='tight')
        self.plot_canvas = FigureCanvasQTAgg(self.plot_figure)
        self.plot_axes = self.plot_figure.add_subplot()
        self.setup_empty_axes()

        # Matplotlib's own zoom / pan / save toolbar
        self.plot_toolbar = NavigationToolbar2QT(self.plot_canvas, self)
        self.plot_toolbar.setObjectName('plotToolbar')

        self.plot_frame = QFrame()
        self.plot_frame.setObjectName('plotFrame')
        plot_frame_layout = QVBoxLayout(self.plot_frame)
        plot_frame_layout.setContentsMargins(10, 6, 10, 10)
        plot_frame_layout.addWidget(self.plot_toolbar)
        plot_frame_layout.addWidget(self.plot_canvas, stretch=1)

        # ---------- Bottom row: close button ----------
        self.close_graphs_button = QPushButton('Close Graphs')
        self.close_graphs_button.setObjectName('closeGraphsButton')   # same light red style as in the main window

        bottom_row = QHBoxLayout()
        bottom_row.addStretch()
        bottom_row.addWidget(self.close_graphs_button)

        # ---------- Main layout ----------
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(20, 16, 20, 16)
        main_layout.setSpacing(14)
        main_layout.addWidget(self.title_label)
        main_layout.addLayout(controls_row)
        main_layout.addWidget(self.plot_frame, stretch=1)
        main_layout.addLayout(bottom_row)

        # Connect the buttons
        self.close_graphs_button.clicked.connect(self.hide_clicked)
        self.plot_button.clicked.connect(self.plot_graph)
        self.clear_button.clicked.connect(self.clear_graph)
        self.export_csv_button.clicked.connect(self.export_csv)

    # Hides the graph window (like the Close Graphs button in the main window),
    # so "Open Graphs" can show it again with the graph still on it
    def hide_clicked(self):
        self.hide()

    def setup_empty_axes(self):
        self.plot_axes.set_facecolor(PLOT_BACKGROUND_COLOR)
        self.plot_axes.set_title('Body temperature over time', color=PLOT_TEXT_COLOR)
        self.plot_axes.set_xlabel('Time (s)', color=PLOT_TEXT_COLOR)
        self.plot_axes.set_ylabel('Temperature (°C)', color=PLOT_TEXT_COLOR)
        self.plot_axes.tick_params(colors=PLOT_TEXT_COLOR)
        self.plot_axes.grid(True, color=PLOT_GRID_COLOR)
        for spine in self.plot_axes.spines.values():
            spine.set_color(PLOT_GRID_COLOR)


if __name__ == '__main__':
    from Main import HeatTransfer, STYLE_SHEET_PATH

    app = QApplication()
    app.setStyleSheet(STYLE_SHEET_PATH.read_text(encoding='utf-8'))
    heat_transfer_window = HeatTransfer()   # created only so the graph window has its reference
    graph_window = GraphWindow(heat_transfer_window)
    graph_window.show()
    app.exec()
