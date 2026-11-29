import math
from pathlib import Path

from PySide6.QtWidgets import (
    QApplication, QWidget, QLabel, QSlider, QDoubleSpinBox, QAbstractSpinBox,
    QPushButton, QFrame, QGroupBox, QVBoxLayout, QHBoxLayout, QFormLayout, QSpinBox,
    QComboBox, QMessageBox,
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
BODY_HIGHLIGHT_AMOUNT = 0.4 # 0 = flat colour, 1 = white shine in the middle of the circle
BODY_BORDER_DARKNESS = 0.7  # border colour = circle colour * this (smaller = darker border)


TIMER_INTERVAL_MS = 1000   # כל כמה אלפיות שנייה רץ טיק
TIME_STEP = 1.0          # Δt: כמה שניות סימולציה עוברות בכל טיק
# Normal speed (x1) = real time: 1 tick every 1000 ms = 1 simulated second per real second.
# Faster speeds divide the interval: x10 -> a tick every 100 ms.
SPEED_OPTIONS = [1, 2, 5, 10, 20, 50, 100]

# ---------- End of the simulation ----------
EQUILIBRIUM_TOLERANCE = 0.05   # °C: the run ends when the bodies are closer than this


# ---------- Materials: specific heat capacity in J/(kg·K) ----------
MATERIALS = {
    'Aluminum': 900,
    'Glass': 840,
    'Iron': 450,
    'Copper': 385,
    'Lead': 128,
}
CUSTOM_MATERIAL = 'Custom'   #ערך שהמשתמש הקליד בעצמו

HEATER_POWER_MAX = 5000

# ---------- Heat pulses moving along the pipe (on top of the pipe colours) ----------
PIPE_ANIMATION_INTERVAL_MS = 40   # 25 frames per second, at every simulation speed
PIPE_PULSE_COUNT = 3              # how many glowing pulses are on the pipe at once
PIPE_PULSE_WIDTH = 0.06           # half-width of a pulse (part of the pipe length, 0-1)
PIPE_PULSE_SPEED = 0.012          # how far a pulse moves each frame (part of the pipe length)
PIPE_PULSE_FULL_GLOW_DIFFERENCE = 50   # °C difference at which the pulses glow at full strength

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

        # A second timer only for the heat pulses on the pipe, so they move smoothly at every speed
        self.pulse_phase = 0.0
        self.pipe_animation_timer = QTimer(self)
        self.pipe_animation_timer.timeout.connect(self.animate_pipe)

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
        self.time_display.setSuffix(' s')   # simulated seconds (each tick = TIME_STEP seconds)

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
        # Expected result, above the heat flow (same height as the timer row, keeps the pipe centred on the bodies)
        self.expected_label = QLabel()
        self.expected_label.setObjectName('expectedLabel')
        self.expected_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.expected_label.setFixedHeight(PIPE_SIDE_ROW_HEIGHT)

        pipe_column.addStretch()
        pipe_column.addWidget(self.expected_label)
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
        self.body_1_heat_capacity_input.setValue(MATERIALS['Iron'])
        self.body_1_heat_capacity_input.setSuffix(' J/(kg·K)')

        #בחירת חומר: ממלאת את קיבול החום אוטומטית
        self.body_1_material_combo_box = QComboBox()
        self.body_1_material_combo_box.addItems([CUSTOM_MATERIAL] + list(MATERIALS))
        self.body_1_material_combo_box.setCurrentText('Iron')
        self.body_1_material_combo_box.currentTextChanged.connect(lambda: self.material_method(1))
        self.body_1_heat_capacity_input.valueChanged.connect(lambda: self.heat_capacity_method(1))

        #גוף חימום: הספק קבוע שנכנס לגוף בכל שנייה
        self.body_1_heater_input = QDoubleSpinBox()
        self.body_1_heater_input.setRange(0, HEATER_POWER_MAX)
        self.body_1_heater_input.setValue(0)
        self.body_1_heater_input.setSuffix(' W')

        body_1_form = QFormLayout(self.body_1_group)
        body_1_form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        body_1_form.addRow(self.create_form_label('Temperature:'), self.body_1_temperature_display)
        body_1_form.addRow(self.body_1_temperature_slider)
        body_1_form.addRow(self.create_temperature_range_row())
        body_1_form.addRow(self.create_form_label('Mass:'), self.body_1_mass_input)
        body_1_form.addRow(self.create_form_label('Material:'), self.body_1_material_combo_box)
        body_1_form.addRow(self.create_form_label('Heat capacity:'), self.body_1_heat_capacity_input)
        body_1_form.addRow(self.create_form_label('Heater power:'), self.body_1_heater_input)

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
        self.body_2_heat_capacity_input.setValue(MATERIALS['Aluminum'])
        self.body_2_heat_capacity_input.setSuffix(' J/(kg·K)')

        #בחירת חומר: ממלאת את קיבול החום אוטומטית
        self.body_2_material_combo_box = QComboBox()
        self.body_2_material_combo_box.addItems([CUSTOM_MATERIAL] + list(MATERIALS))
        self.body_2_material_combo_box.setCurrentText('Aluminum')
        self.body_2_material_combo_box.currentTextChanged.connect(lambda: self.material_method(2))
        self.body_2_heat_capacity_input.valueChanged.connect(lambda: self.heat_capacity_method(2))

        #גוף חימום: הספק קבוע שנכנס לגוף בכל שנייה
        self.body_2_heater_input = QDoubleSpinBox()
        self.body_2_heater_input.setRange(0, HEATER_POWER_MAX)
        self.body_2_heater_input.setValue(0)
        self.body_2_heater_input.setSuffix(' W')

        body_2_form = QFormLayout(self.body_2_group)
        body_2_form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        body_2_form.addRow(self.create_form_label('Temperature:'), self.body_2_temperature_display)
        body_2_form.addRow(self.body_2_temperature_slider)
        body_2_form.addRow(self.create_temperature_range_row())
        body_2_form.addRow(self.create_form_label('Mass:'), self.body_2_mass_input)
        body_2_form.addRow(self.create_form_label('Material:'), self.body_2_material_combo_box)
        body_2_form.addRow(self.create_form_label('Heat capacity:'), self.body_2_heat_capacity_input)
        body_2_form.addRow(self.create_form_label('Heater power:'), self.body_2_heater_input)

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

        # Simulation speed: x1 = real time, bigger = faster (can be changed while running)
        self.speed_label = QLabel('Speed:')
        self.speed_combo_box = QComboBox()
        for speed in SPEED_OPTIONS:
            self.speed_combo_box.addItem('x1 (real time)' if speed == 1 else f'x{speed}')
        self.speed_combo_box.currentIndexChanged.connect(self.speed_method)

        self.open_graphs_button = QPushButton('Open Graphs')
        self.open_graphs_button.setObjectName('openGraphsButton')

        self.close_graphs_button = QPushButton('Close Graphs')
        self.close_graphs_button.setObjectName('closeGraphsButton')

        self.about_button = QPushButton('About')

        buttons_row = QHBoxLayout()
        buttons_row.addWidget(self.start_stop_button)
        buttons_row.addWidget(self.reset_button)
        buttons_row.addSpacing(16)
        buttons_row.addWidget(self.speed_label)
        buttons_row.addWidget(self.speed_combo_box)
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

        # Recalculate the expected result whenever a setting changes
        self.body_1_mass_input.valueChanged.connect(self.update_expected_label)
        self.body_2_mass_input.valueChanged.connect(self.update_expected_label)
        self.body_1_heat_capacity_input.valueChanged.connect(self.update_expected_label)
        self.body_2_heat_capacity_input.valueChanged.connect(self.update_expected_label)
        self.thermal_conductance_input.valueChanged.connect(self.update_expected_label)
        self.body_1_heater_input.valueChanged.connect(self.update_expected_label)
        self.body_2_heater_input.valueChanged.connect(self.update_expected_label)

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
        self.update_expected_label()

    #נבחר חומר מהרשימה- מעתיקים את קיבול החום שלו לשדה
    def material_method(self, i):
        if i == 1:
            combo_box, capacity_input = self.body_1_material_combo_box, self.body_1_heat_capacity_input
        else:
            combo_box, capacity_input = self.body_2_material_combo_box, self.body_2_heat_capacity_input
        name = combo_box.currentText()
        if name != CUSTOM_MATERIAL:
            capacity_input.setValue(MATERIALS[name])

    #המשתמש שינה את קיבול החום ידנית: הרשימה עוברת ל-Custom
    def heat_capacity_method(self, i):
        if i == 1:
            combo_box, capacity_input = self.body_1_material_combo_box, self.body_1_heat_capacity_input
        else:
            combo_box, capacity_input = self.body_2_material_combo_box, self.body_2_heat_capacity_input
        name = combo_box.currentText()
        if name != CUSTOM_MATERIAL and MATERIALS[name] != capacity_input.value():
            combo_box.setCurrentText(CUSTOM_MATERIAL)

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
        red = int(min(temperature, TEMPERATURE_MAX) / TEMPERATURE_MAX * 255)   # לא יעבור את 255 גם מעל 200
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
    # While the simulation runs, glowing heat pulses move along the pipe from the hot body to the cold one.
    def update_pipe_color(self):
        temperature_1 = self.body_1_temperature_display.value()
        temperature_2 = self.body_2_temperature_display.value()
        body_1_red = int((temperature_1 / TEMPERATURE_MAX) * 255)
        body_2_red = int((temperature_2 / TEMPERATURE_MAX) * 255)

        # Every stop is (position on the pipe 0-1, colour). Start with the two ends.
        stops = [(0.0, f'rgb({body_1_red}, 0, 0)'), (1.0, f'rgb({body_2_red}, 0, 0)')]

        if self.pipe_animation_timer.isActive():
            # Pulses glow less as the temperatures get closer (less heat flows)
            glow = min(1.0, abs(temperature_1 - temperature_2) / PIPE_PULSE_FULL_GLOW_DIFFERENCE)
            for pulse_number in range(PIPE_PULSE_COUNT):
                pulse_centre = (self.pulse_phase + pulse_number / PIPE_PULSE_COUNT) % 1
                # Each pulse = normal pipe colour, bright in the middle, normal pipe colour again
                for offset, pulse_glow in ((-PIPE_PULSE_WIDTH, 0), (0, glow), (PIPE_PULSE_WIDTH, 0)):
                    position = pulse_centre + offset
                    if 0 < position < 1:
                        stops.append((position, self.pipe_color_at(position, body_1_red, body_2_red, pulse_glow)))

        stops.sort()   # Qt needs the stops in order along the pipe
        stops_text = ', '.join(f'stop:{position:.3f} {color}' for position, color in stops)

        self.heat_pipe.setStyleSheet(f"""
            background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0, {stops_text});
            border-top: 3px solid #b8bfcc;      /* light top edge  -> looks round */
            border-bottom: 3px solid #3d4455;   /* dark bottom edge */
        """)

    # The pipe colour at a point (0 = Body 1 end, 1 = Body 2 end), mixed with a warm glow (0 = none, 1 = full)
    @staticmethod
    def pipe_color_at(position, body_1_red, body_2_red, glow):
        red = body_1_red + (body_2_red - body_1_red) * position
        red = int(red + (255 - red) * glow)
        green = int(190 * glow)
        blue = int(80 * glow)
        return f'rgb({red}, {green}, {blue})'

    # Moves the pulses one small step, in the direction the heat flows (from the hotter body)
    def animate_pipe(self):
        if self.body_1_temperature_display.value() >= self.body_2_temperature_display.value():
            self.pulse_phase = (self.pulse_phase + PIPE_PULSE_SPEED) % 1   # left -> right
        else:
            self.pulse_phase = (self.pulse_phase - PIPE_PULSE_SPEED) % 1   # right -> left
        self.update_pipe_color()

    # "The expected final temperature is ... and it should take about ..."
    def update_expected_label(self):
        if self.timer.isActive():
            return
        if self.body_1_heater_input.value() > 0 or self.body_2_heater_input.value() > 0:
            self.expected_label.setText('Heaters are on: the temperatures keep rising,\nso there is no single final temperature')
            return
        temperature_1 = self.body_1_temperature_display.value()
        temperature_2 = self.body_2_temperature_display.value()
        heat_capacity_1 = self.body_1_mass_input.value() * self.body_1_heat_capacity_input.value()   # m·c  [J/K]
        heat_capacity_2 = self.body_2_mass_input.value() * self.body_2_heat_capacity_input.value()
        conductance = self.thermal_conductance_input.value()

        # Energy is conserved, so the final temperature is the m·c-weighted average
        final_temperature = (heat_capacity_1 * temperature_1 + heat_capacity_2 * temperature_2) / (heat_capacity_1 + heat_capacity_2)

        difference = abs(temperature_1 - temperature_2)
        if difference < EQUILIBRIUM_TOLERANCE + 0.1:   # + 0.1 because the displays round to 1 decimal
            self.expected_label.setText(f'Both bodies are already at the same temperature ({final_temperature:.1f} °C)')
            return

        # The difference shrinks exponentially: ΔT(t) = ΔT0 · e^(-t/τ),  τ = 1 / (k · (1/C1 + 1/C2))
        time_constant = 1 / (conductance * (1 / heat_capacity_1 + 1 / heat_capacity_2))
        expected_time = time_constant * math.log(difference / EQUILIBRIUM_TOLERANCE)

        self.expected_label.setText(f'The expected final temperature is {final_temperature:.1f} °C\n'
                                    f'and it should take about {self.format_time(expected_time)}')

    def start_stop_method_button(self, checked: bool):
        self.start_stop_button.setText("Stop" if checked else "Start")
        self.lock_inputs(checked)   # no changes to the bodies while the simulation runs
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
            self.timer.start(self.current_timer_interval())
            self.pipe_animation_timer.start(PIPE_ANIMATION_INTERVAL_MS)
        else:
            self.timer.stop()
            self.pipe_animation_timer.stop()
            self.update_pipe_color()       # the pipe without pulses
            self.update_expected_label()   # expected result from the current temperatures

    # Turns the bodies' sliders/inputs and the conductance off (True) or back on (False)
    def lock_inputs(self, locked):
        for input_widget in (self.body_1_temperature_slider, self.body_1_mass_input, self.body_1_heat_capacity_input,
                             self.body_2_temperature_slider, self.body_2_mass_input, self.body_2_heat_capacity_input,
                             self.body_1_material_combo_box, self.body_2_material_combo_box,
                             self.thermal_conductance_input):
            input_widget.setEnabled(not locked)

    # Milliseconds between ticks for the chosen speed: x1 -> 1000 ms, x10 -> 100 ms ...
    def current_timer_interval(self):
        speed = SPEED_OPTIONS[self.speed_combo_box.currentIndex()]
        return int(TIMER_INTERVAL_MS / speed)

    # Changing the speed while running takes effect right away
    def speed_method(self):
        if self.timer.isActive():
            self.timer.setInterval(self.current_timer_interval())

    def timer_method(self):
        heat_current_1 = self.calc_method()
        self.simulation_time += TIME_STEP
        self.time_history.append(self.simulation_time)
        self.body1_temp_history.append(self.body_1.temperature)
        self.body2_temp_history.append(self.body_2.temperature)
        self.time_display.setValue(int(self.simulation_time))
        # The arrow points the way the heat goes: heat_current_1 > 0 means heat flows INTO body 1
        arrow = 'Body 1  ←  Body 2' if heat_current_1 > 0 else 'Body 1  →  Body 2'
        self.heat_flow_label.setText(f'Heat flow: {abs(heat_current_1):.2f} W   ({arrow})')
        self.show_temperature(1, self.body_1.temperature)
        self.show_temperature(2, self.body_2.temperature)
        self.graph_window.live_update()   # live drawing of the graph while the simulation runs

        # End of the simulation
        heaters_on = self.body_1_heater_input.value() > 0 or self.body_2_heater_input.value() > 0
        if heaters_on:
            # עם חימום אין שיווי משקל, ולכן עוצרים כשגוף מגיע לקצה הסקאלה
            if max(self.body_1.temperature, self.body_2.temperature) >= TEMPERATURE_MAX:
                self.start_stop_button.setChecked(False)
                self.heat_flow_label.setText(f'Stopped: a body reached {TEMPERATURE_MAX} °C')
        elif abs(self.body_1.temperature - self.body_2.temperature) < EQUILIBRIUM_TOLERANCE:
            self.start_stop_button.setChecked(False)   # stops the timers and unlocks the inputs
            self.show_end_message()

    #חלון קופץ כשהסימולציה מתאזנת- מראה את נתוני הסיום של הסימולציה ומאפשר לעבור ישירות לחלון הגרפים בעזרת הלחצן המתאיםץ כאשר לוחצים על כל לחצן הפנייה מהחלון הקופץ, נפתח החלון הרלוונטי ונעלם החלון הקופץ באופן מיידי
    def show_end_message(self):
        final_temperature = (self.body_1.temperature + self.body_2.temperature) / 2

        end_message = QMessageBox(self)
        end_message.setWindowTitle('Simulation ended')
        end_message.setIcon(QMessageBox.Icon.Information)
        end_message.setText('The simulation has ended- both bodies reached the same temperature.')
        end_message.setInformativeText(f'Final temperature: {final_temperature:.1f} °C\n'
                                       f'Time it took: {self.format_time(self.simulation_time)}')

        open_graphs_button = QPushButton('Open Graphs')
        open_graphs_button.setObjectName('openGraphsButton')   # same light green style as in the main window
        end_message.addButton(open_graphs_button, QMessageBox.ButtonRole.AcceptRole)
        end_message.addButton('Close', QMessageBox.ButtonRole.RejectRole)

        end_message.exec()
        if end_message.clickedButton() == open_graphs_button:
            self.show_clicked()

    # 700 -> "700 s (11 min 40 s)",  45 -> "45 s"
    @staticmethod
    def format_time(seconds):
        seconds = round(seconds)
        if seconds < 60:
            return f'{seconds} s'
        return f'{seconds} s ({seconds // 60} min {seconds % 60} s)'

    def calc_method(self):
        conductance = self.thermal_conductance_input.value()
        heat_current_1 = conductance * (self.body_2.temperature - self.body_1.temperature)
        heat_current_2 = conductance * (self.body_1.temperature - self.body_2.temperature)
        delta_heat_1 = (heat_current_1 + self.body_1_heater_input.value()) * TIME_STEP         # החום שעבר דרך הצינור + החום מגוף החימום, באותו צעד זמן
        delta_heat_2 = (heat_current_2 + self.body_2_heater_input.value()) * TIME_STEP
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