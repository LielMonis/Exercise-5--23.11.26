from pathlib import Path

from PySide6.QtWidgets import (
    QApplication, QWidget, QLabel, QSlider, QDoubleSpinBox, QAbstractSpinBox,
    QPushButton, QFrame, QGroupBox, QVBoxLayout, QHBoxLayout, QFormLayout, QSpinBox
)
from PySide6.QtCore import Qt, QTimer

from GraphWindow import GraphWindow
from About import About_window
from Body import Body

STYLE_SHEET_PATH = Path(__file__).parent / 'style.qss'        # חיבור הקובץ הנוכחי בתוך התיקייה הנוכחית לקובץ העיצוב הכללי שנוצר

TEMPERATURE_MIN = 0
TEMPERATURE_MAX = 200
FORM_LABEL_WIDTH = 105
BODY_VISUAL_SIZE = 140
PIPE_HEIGHT = 26
PIPE_SIDE_ROW_HEIGHT = 36   # same height above and below the pipe keeps it centred on the bodies

# ---------- Body circle colours ----------
BODY_RED_MIN = 0            # red value 0-255
BODY_RED_MAX = 255          # red value 0-255
BODY_HIGHLIGHT_AMOUNT = 0.4 # 0 = flat colour, 1 = white shine in the middle of the circle
BODY_BORDER_DARKNESS = 0.7  # border colour = circle colour * this (smaller = darker border)

#לצורך הנוחות וייעול התהליך, שניית סימולציה בכל צעד אך ישנם 20 צעדים בכל שנייה אמיתית
TIMER_INTERVAL_MS = 50   # כל כמה אלפיות שנייה רץ טיק
TIME_STEP = 1.0          # Δt: כמה שניות סימולציה עוברות בכל טיק

class HeatTransfer(QWidget):

    def __init__(self):
        super().__init__()
        self.graph_window = GraphWindow(self)
        self.about_window = About_window()

        self.simulation_time = 0.0
        self.time_history = []
        self.body1_temp_history = []
        self.body2_temp_history = []
        
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.timer_method)

        self.time_display = QSpinBox()
        self.time_display.setRange(0, 10000)
        self.time_display.setReadOnly(True)
        self.time_display.setButtonSymbols(QSpinBox.ButtonSymbols.NoButtons)
        self.time_display.setObjectName('timerDisplay')

        self.setupUI()

    def setupUI(self):
        self.setWindowTitle('Heat Transfer Simulation')
        self.setMinimumSize(880, 640)

        # ---------- Title ----------
        self.title_label = QLabel('Heat Transfer Between Two Bodies')
        self.title_label.setObjectName('titleLabel')
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # ---------- Simulation scene: Body 1 ==== pipe ==== Body 2 ----------
        self.body_1_visual = QLabel('Body 1')
        self.body_1_visual.setObjectName('body1Visual')
        self.body_1_visual.setFixedSize(BODY_VISUAL_SIZE, BODY_VISUAL_SIZE)
        self.body_1_visual.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.body_2_visual = QLabel('Body 2')
        self.body_2_visual.setObjectName('body2Visual')
        self.body_2_visual.setFixedSize(BODY_VISUAL_SIZE, BODY_VISUAL_SIZE)
        self.body_2_visual.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # Shows the transferred heat once the simulation logic is added
        self.heat_flow_label = QLabel('Heat flow: 0.00 W')
        self.heat_flow_label.setObjectName('heatFlowLabel')
        self.heat_flow_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.heat_flow_label.setFixedHeight(PIPE_SIDE_ROW_HEIGHT)

        # The pipe that connects the two bodies
        self.heat_pipe = QFrame()
        self.heat_pipe.setObjectName('heatPipe')
        self.heat_pipe.setFixedHeight(PIPE_HEIGHT)

        # Thermal conductance belongs to the pipe, so its input sits under it
        self.thermal_conductance_label = QLabel('Thermal conductance:')
        self.thermal_conductance_input = QDoubleSpinBox()
        self.thermal_conductance_input.setRange(0.01, 10000)
        self.thermal_conductance_input.setValue(10.0)
        self.thermal_conductance_input.setSuffix(' W/K')

        conductance_row = QHBoxLayout()
        conductance_row.addStretch()
        conductance_row.addWidget(self.thermal_conductance_label)
        conductance_row.addWidget(self.thermal_conductance_input)
        conductance_row.addStretch()

        self.conductance_row_widget = QWidget()
        self.conductance_row_widget.setObjectName('conductanceRow')
        self.conductance_row_widget.setFixedHeight(PIPE_SIDE_ROW_HEIGHT)
        self.conductance_row_widget.setLayout(conductance_row)
        conductance_row.setContentsMargins(0, 0, 0, 0)

        self.timer_label = QLabel('Time:')
        self.time_display.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.time_display.setMinimumWidth(90)
        self.time_display.setSuffix(' s')   # the timer ticks every 1000 ms, so the counter is in seconds

        timer_row = QHBoxLayout()
        timer_row.setContentsMargins(0, 0, 0, 0)
        timer_row.addStretch()
        timer_row.addWidget(self.timer_label)
        timer_row.addWidget(self.time_display)
        timer_row.addStretch()

        self.timer_row_widget = QWidget()
        self.timer_row_widget.setObjectName('timerRow')
        self.timer_row_widget.setFixedHeight(PIPE_SIDE_ROW_HEIGHT)
        self.timer_row_widget.setLayout(timer_row)

        pipe_column = QVBoxLayout()
        pipe_column.setSpacing(6)
        pipe_column.addStretch()
        pipe_column.addSpacing(PIPE_SIDE_ROW_HEIGHT + 6)   # empty space on top = same height as the timer row, keeps the pipe centred on the bodies
        pipe_column.addWidget(self.heat_flow_label)
        pipe_column.addWidget(self.heat_pipe)
        pipe_column.addWidget(self.conductance_row_widget)
        pipe_column.addWidget(self.timer_row_widget)
        pipe_column.addStretch()

        self.simulation_scene = QFrame()
        self.simulation_scene.setObjectName('simulationScene')
        scene_layout = QHBoxLayout(self.simulation_scene)
        scene_layout.setContentsMargins(30, 16, 30, 16)
        scene_layout.setSpacing(0)   # no gap, so the pipe touches both bodies
        scene_layout.addWidget(self.body_1_visual)
        scene_layout.addLayout(pipe_column, stretch=1)
        scene_layout.addWidget(self.body_2_visual)

        # ---------- Body 1 controls ----------
        self.body_1_group = QGroupBox('Body 1')
        self.body_1_group.setObjectName('body1Group')

        self.body_1_temperature_slider = QSlider(Qt.Orientation.Horizontal)
        self.body_1_temperature_slider.setRange(TEMPERATURE_MIN, TEMPERATURE_MAX)
        self.body_1_temperature_slider.setValue(150)
        self.body_1_temperature_slider.valueChanged.connect(lambda: self.slider_method(1))

        self.body_1_temperature_display = QDoubleSpinBox()
        self.body_1_temperature_display.setReadOnly(True)
        self.body_1_temperature_display.setButtonSymbols(QAbstractSpinBox.ButtonSymbols.NoButtons)   # no up/down arrows
        self.body_1_temperature_display.setRange(TEMPERATURE_MIN, TEMPERATURE_MAX)
        self.body_1_temperature_display.setDecimals(1)
        self.body_1_temperature_display.setSuffix(' °C')
        self.body_1_temperature_display.setValue(150)
        self.body_1_temperature_display.setObjectName('temperatureDisplay')
        self.body_1_temperature_display.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.body_1_mass_input = QDoubleSpinBox()
        self.body_1_mass_input.setRange(0.01, 10000)
        self.body_1_mass_input.setValue(1.0)
        self.body_1_mass_input.setSuffix(' kg')

        self.body_1_heat_capacity_input = QDoubleSpinBox()
        self.body_1_heat_capacity_input.setRange(0.01, 100000)
        self.body_1_heat_capacity_input.setDecimals(1)
        self.body_1_heat_capacity_input.setValue(4186)
        self.body_1_heat_capacity_input.setSuffix(' J/(kg·K)')

        body_1_form = QFormLayout(self.body_1_group)
        body_1_form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        body_1_form.addRow(self.create_form_label('Temperature:'), self.body_1_temperature_display)
        body_1_form.addRow(self.body_1_temperature_slider)
        body_1_form.addRow(self.create_temperature_range_row())
        body_1_form.addRow(self.create_form_label('Mass:'), self.body_1_mass_input)
        body_1_form.addRow(self.create_form_label('Heat capacity:'), self.body_1_heat_capacity_input)

        # ---------- Body 2 controls ----------
        self.body_2_group = QGroupBox('Body 2')
        self.body_2_group.setObjectName('body2Group')

        self.body_2_temperature_slider = QSlider(Qt.Orientation.Horizontal)
        self.body_2_temperature_slider.setRange(TEMPERATURE_MIN, TEMPERATURE_MAX)
        self.body_2_temperature_slider.setValue(25)
        self.body_2_temperature_slider.valueChanged.connect(lambda: self.slider_method(2))

        self.body_2_temperature_display = QDoubleSpinBox()
        self.body_2_temperature_display.setReadOnly(True)
        self.body_2_temperature_display.setButtonSymbols(QAbstractSpinBox.ButtonSymbols.NoButtons)   # no up/down arrows
        self.body_2_temperature_display.setRange(TEMPERATURE_MIN, TEMPERATURE_MAX)
        self.body_2_temperature_display.setDecimals(1)
        self.body_2_temperature_display.setSuffix(' °C')
        self.body_2_temperature_display.setValue(25)
        self.body_2_temperature_display.setObjectName('temperatureDisplay')
        self.body_2_temperature_display.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.body_2_mass_input = QDoubleSpinBox()
        self.body_2_mass_input.setRange(0.01, 10000)
        self.body_2_mass_input.setValue(1.0)
        self.body_2_mass_input.setSuffix(' kg')

        self.body_2_heat_capacity_input = QDoubleSpinBox()
        self.body_2_heat_capacity_input.setRange(0.01, 100000)
        self.body_2_heat_capacity_input.setDecimals(1)
        self.body_2_heat_capacity_input.setValue(900)
        self.body_2_heat_capacity_input.setSuffix(' J/(kg·K)')

        body_2_form = QFormLayout(self.body_2_group)
        body_2_form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        body_2_form.addRow(self.create_form_label('Temperature:'), self.body_2_temperature_display)
        body_2_form.addRow(self.body_2_temperature_slider)
        body_2_form.addRow(self.create_temperature_range_row())
        body_2_form.addRow(self.create_form_label('Mass:'), self.body_2_mass_input)
        body_2_form.addRow(self.create_form_label('Heat capacity:'), self.body_2_heat_capacity_input)

        controls_row = QHBoxLayout()
        controls_row.setSpacing(20)
        controls_row.addWidget(self.body_1_group)
        controls_row.addWidget(self.body_2_group)

        # ---------- Buttons ----------
        self.start_stop_button = QPushButton('Start')
        self.start_stop_button.setObjectName('startStopButton')
        self.start_stop_button.setCheckable(True)
        self.start_stop_button.toggled.connect(self.start_stop_method_button)

        self.reset_button = QPushButton('Reset')
        self.reset_button.setObjectName('resetButton')
        self.reset_button.clicked.connect(self.reset_method)

        self.open_graphs_button = QPushButton('Open Graphs')
        self.open_graphs_button.setObjectName('openGraphsButton')

        self.close_graphs_button = QPushButton('Close Graphs')
        self.close_graphs_button.setObjectName('closeGraphsButton')

        self.about_button = QPushButton('About')

        buttons_row = QHBoxLayout()
        buttons_row.addWidget(self.start_stop_button)
        buttons_row.addWidget(self.reset_button)
        buttons_row.addStretch()
        buttons_row.addWidget(self.open_graphs_button)
        buttons_row.addWidget(self.close_graphs_button)
        buttons_row.addWidget(self.about_button)

        # ---------- Main layout ----------
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(20, 16, 20, 16)
        main_layout.setSpacing(14)
        main_layout.addWidget(self.title_label)
        main_layout.addWidget(self.simulation_scene, stretch=1)
        main_layout.addLayout(controls_row)
        main_layout.addLayout(buttons_row)

        #חיבור הלחצנים לפתיחת וסגירת הגרף
        self.open_graphs_button.clicked.connect(self.show_clicked)
        self.close_graphs_button.clicked.connect(self.hide_clicked)

        #חיבור לחצן האודות
        self.about_button.clicked.connect(self.open_about)

        # Colour the circles by their starting temperatures
        self.slider_method(1)
        self.slider_method(2)

    #פונקציות לפתיחת וסגירת הגרף
    def show_clicked(self):
        self.graph_window.show()
    def hide_clicked(self):
        self.graph_window.hide()

    def open_about(self):
        self.about_window.show()

    #פונקציה מובנית של פיי-סייד 6 שסוגרת את כלל החלונות המשניים כשהחלון הראשי נסגר
    def closeEvent(self, event):
        self.graph_window.close()
        self.about_window.close()

    def slider_method (self,i):
        if i == 1:
            value = self.body_1_temperature_slider.value()
            self.body_1_temperature_display.setValue(value)
            self.update_body_color(self.body_1_visual, value)
        else:
            value = self.body_2_temperature_slider.value()
            self.body_2_temperature_display.setValue(value)
            self.update_body_color(self.body_2_visual, value)
        self.update_pipe_color()

    def show_temperature(self, i, temperature):
        if i == 1:
            slider = self.body_1_temperature_slider
            display = self.body_1_temperature_display
            visual = self.body_1_visual
        else:
            slider = self.body_2_temperature_slider
            display = self.body_2_temperature_display
            visual = self.body_2_visual
        slider.setValue(round(temperature))
        display.setValue(temperature)
        self.update_body_color(visual, temperature)
        self.update_pipe_color()

    #משנה אך ורק את רכיב הצבע האדום בטווח הצבעים ולמען העיצוב משחק מעט עם הגבולות והגוונים (rgb(red, 0, 0))
    def update_body_color(self, body_visual, temperature):
        red = int((temperature/TEMPERATURE_MAX)*255)
        # Lighter shine in the middle and a darker border, so it looks round and not flat
        highlight_red = int(red + (255 - red) * BODY_HIGHLIGHT_AMOUNT)
        highlight_other = int(255 * BODY_HIGHLIGHT_AMOUNT)
        border_red = int(red * BODY_BORDER_DARKNESS)
        body_visual.setStyleSheet(f"""
            background-color: qradialgradient(cx:0.5, cy:0.5, radius:0.7, fx:0.4, fy:0.4,
                stop:0 rgb({highlight_red}, {highlight_other}, {highlight_other}),
                stop:1 rgb({red}, 0, 0));
            border: 2px solid rgb({border_red}, 0, 0);
        """)

    # Colours the pipe from Body 1's colour (left) to Body 2's colour (right).
    # Same temperatures -> one even colour = no heat flowing.
    def update_pipe_color(self):
        body_1_red = int((self.body_1_temperature_display.value() / TEMPERATURE_MAX) * 255)
        body_2_red = int((self.body_2_temperature_display.value() / TEMPERATURE_MAX) * 255)

        self.heat_pipe.setStyleSheet(f"""
            background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                stop:0 rgb({body_1_red}, 0, 0),
                stop:1 rgb({body_2_red}, 0, 0));
            border-top: 3px solid #b8bfcc;      /* light top edge  -> looks round */
            border-bottom: 3px solid #3d4455;   /* dark bottom edge */
        """)

    def start_stop_method_button(self, checked: bool):
        self.start_stop_button.setText("Stop" if checked else "Start")
        if checked:
            # משיכת הערכים המוזנים
            self.body_1 = Body(self.body_1_mass_input.value(),
                               self.body_1_heat_capacity_input.value(),
                               self.body_1_temperature_display.value())
            self.body_2 = Body(self.body_2_mass_input.value(),
                               self.body_2_heat_capacity_input.value(),
                               self.body_2_temperature_display.value())
            #איפוס הזמן והרשימות כדי שלא יישארו נתונים מהניסוי האחרון
            self.simulation_time = 0.0
            self.time_history = [0.0]           #לצורך התחלת הגרף ב-0
            self.body1_temp_history = [self.body_1.temperature]
            self.body2_temp_history = [self.body_2.temperature]
            self.time_display.setValue(0)
            self.timer.start(TIMER_INTERVAL_MS)
        else:
            self.timer.stop()

    def timer_method(self):
        heat_current_1 = self.calc_method()
        self.simulation_time += TIME_STEP
        self.time_history.append(self.simulation_time)
        self.body1_temp_history.append(self.body_1.temperature)
        self.body2_temp_history.append(self.body_2.temperature)
        self.time_display.setValue(int(self.simulation_time))
        self.heat_flow_label.setText(f'Heat flow: {abs(heat_current_1):.2f} W')
        self.show_temperature(1, self.body_1.temperature)
        self.show_temperature(2, self.body_2.temperature)

    def calc_method(self):
        conductance = self.thermal_conductance_input.value()
        heat_current_1 = conductance * (self.body_2.temperature - self.body_1.temperature)
        heat_current_2 = conductance * (self.body_1.temperature - self.body_2.temperature)
        delta_heat_1 = heat_current_1 * TIME_STEP
        delta_heat_2 = heat_current_2 * TIME_STEP   
        self.body_1.add_heat(delta_heat_1)
        self.body_2.add_heat(delta_heat_2)
        return heat_current_1

    # Brings the simulation back to the beginning of the last run
    def reset_method(self):
        self.start_stop_button.setChecked(False)   # stops the timer and shows "Start" again

        # The first value in each history list = the temperature the run started from
        if self.body1_temp_history:
            self.show_temperature(1, self.body1_temp_history[0])
            self.show_temperature(2, self.body2_temp_history[0])

        self.simulation_time = 0.0
        self.time_history = []
        self.body1_temp_history = []
        self.body2_temp_history = []
        self.time_display.setValue(0)
        self.heat_flow_label.setText('Heat flow: 0.00 W')
    
    @staticmethod                     #מציין שהפונקציה שמופיעה אחכ לא תשתמש במשנה הכללי של המחלקה אך נרשם בתוכה לצורך הנוחות
    def create_form_label(text):
        form_label = QLabel(text)
        form_label.setMinimumWidth(FORM_LABEL_WIDTH)
        return form_label

    @staticmethod
    def create_temperature_range_row():
        # Small "0 °C ............ 200 °C" labels under a temperature slider
        minimum_label = QLabel(f'{TEMPERATURE_MIN} °C')
        minimum_label.setObjectName('rangeLabel')
        maximum_label = QLabel(f'{TEMPERATURE_MAX} °C')
        maximum_label.setObjectName('rangeLabel')

        range_row = QHBoxLayout()
        range_row.setContentsMargins(0, 0, 0, 0)
        range_row.addWidget(minimum_label)
        range_row.addStretch()
        range_row.addWidget(maximum_label)
        return range_row


if __name__ == '__main__':
    app = QApplication()
    app.setStyleSheet(STYLE_SHEET_PATH.read_text(encoding='utf-8'))
    window = HeatTransfer()
    window.show()
    app.exec()