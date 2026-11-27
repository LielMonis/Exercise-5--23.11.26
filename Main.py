from pathlib import Path

from PySide6.QtWidgets import (
    QApplication, QWidget, QLabel, QSlider, QLineEdit, QDoubleSpinBox,
    QPushButton, QFrame, QGroupBox, QVBoxLayout, QHBoxLayout, QFormLayout,
)
from PySide6.QtCore import Qt

STYLE_SHEET_PATH = Path(__file__).parent / 'style.qss'       #חיבור הקובץ הנוכחי בתוך התיקייה הנוכחית לקובץ העיצוב הכללי שנוצר

TEMPERATURE_MIN = 0
TEMPERATURE_MAX = 200
FORM_LABEL_WIDTH = 105


class HeatTransfer(QWidget):

    def __init__(self):
        super().__init__()
        self.setupUI()

    def setupUI(self):
        self.setWindowTitle('Heat Transfer Simulation')
        self.setMinimumSize(880, 580)

        # ---------- Title ----------
        self.title_label = QLabel('Heat Transfer Between Two Bodies')
        self.title_label.setObjectName('titleLabel')
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # ---------- Body 1 ----------
        self.body_1_group = QGroupBox('Body 1')
        self.body_1_group.setObjectName('body1Group')

        self.body_1_visual = QFrame()
        self.body_1_visual.setObjectName('body1Visual')
        self.body_1_visual.setFixedSize(140, 140)

        self.body_1_temperature_slider = QSlider(Qt.Orientation.Horizontal)
        self.body_1_temperature_slider.setRange(TEMPERATURE_MIN, TEMPERATURE_MAX)
        self.body_1_temperature_slider.setValue(150)

        self.body_1_temperature_display = QLineEdit('150 °C')
        self.body_1_temperature_display.setReadOnly(True)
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

        body_1_form = QFormLayout()
        body_1_form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        body_1_form.addRow(self.create_form_label('Temperature:'), self.body_1_temperature_display)
        body_1_form.addRow(self.body_1_temperature_slider)
        body_1_form.addRow(self.create_form_label('Mass:'), self.body_1_mass_input)
        body_1_form.addRow(self.create_form_label('Heat capacity:'), self.body_1_heat_capacity_input)

        body_1_layout = QVBoxLayout(self.body_1_group)
        body_1_layout.addWidget(self.body_1_visual, alignment=Qt.AlignmentFlag.AlignCenter)
        body_1_layout.addLayout(body_1_form)

        # ---------- Body 2 ----------
        self.body_2_group = QGroupBox('Body 2')
        self.body_2_group.setObjectName('body2Group')

        self.body_2_visual = QFrame()
        self.body_2_visual.setObjectName('body2Visual')
        self.body_2_visual.setFixedSize(140, 140)

        self.body_2_temperature_slider = QSlider(Qt.Orientation.Horizontal)
        self.body_2_temperature_slider.setRange(TEMPERATURE_MIN, TEMPERATURE_MAX)
        self.body_2_temperature_slider.setValue(25)

        self.body_2_temperature_display = QLineEdit('25 °C')
        self.body_2_temperature_display.setReadOnly(True)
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

        body_2_form = QFormLayout()
        body_2_form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        body_2_form.addRow(self.create_form_label('Temperature:'), self.body_2_temperature_display)
        body_2_form.addRow(self.body_2_temperature_slider)
        body_2_form.addRow(self.create_form_label('Mass:'), self.body_2_mass_input)
        body_2_form.addRow(self.create_form_label('Heat capacity:'), self.body_2_heat_capacity_input)

        body_2_layout = QVBoxLayout(self.body_2_group)
        body_2_layout.addWidget(self.body_2_visual, alignment=Qt.AlignmentFlag.AlignCenter)
        body_2_layout.addLayout(body_2_form)

        # ---------- Thermal conductance (between the bodies) ----------
        self.conductance_group = QGroupBox('Thermal conductance')
        self.conductance_group.setObjectName('conductanceGroup')
        self.conductance_group.setMaximumWidth(190)

        self.heat_flow_arrow_label = QLabel('⇄')
        self.heat_flow_arrow_label.setObjectName('heatFlowArrow')
        self.heat_flow_arrow_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.thermal_conductance_input = QDoubleSpinBox()
        self.thermal_conductance_input.setRange(0.0, 10000)
        self.thermal_conductance_input.setValue(10.0)
        self.thermal_conductance_input.setSuffix(' W/K')

        conductance_layout = QVBoxLayout(self.conductance_group)
        conductance_layout.addStretch()
        conductance_layout.addWidget(self.heat_flow_arrow_label)
        conductance_layout.addWidget(self.thermal_conductance_input)
        conductance_layout.addStretch()

        bodies_row = QHBoxLayout()
        bodies_row.addWidget(self.body_1_group, stretch=3)
        bodies_row.addWidget(self.conductance_group, stretch=1)
        bodies_row.addWidget(self.body_2_group, stretch=3)

        # ---------- Buttons ----------
        self.start_stop_button = QPushButton('Start')
        self.start_stop_button.setObjectName('startStopButton')
        self.start_stop_button.setCheckable(True)

        self.graphs_button = QPushButton('Graphs')
        self.about_button = QPushButton('About')

        buttons_row = QHBoxLayout()
        buttons_row.addWidget(self.start_stop_button)
        buttons_row.addStretch()
        buttons_row.addWidget(self.graphs_button)
        buttons_row.addWidget(self.about_button)

        # ---------- Main layout ----------
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(20, 16, 20, 16)
        main_layout.setSpacing(14)
        main_layout.addWidget(self.title_label)
        main_layout.addLayout(bodies_row, stretch=1)
        main_layout.addLayout(buttons_row)

    @staticmethod                     #מציין שהפונקציה שמופיעה אחכ לא תשתמש במשנה הכללי של המחלקה אך נרשם בתוכה לצורך הנוחות
    def create_form_label(text):
        form_label = QLabel(text)
        form_label.setMinimumWidth(FORM_LABEL_WIDTH)
        return form_label


if __name__ == '__main__':
    app = QApplication()
    app.setStyleSheet(STYLE_SHEET_PATH.read_text(encoding='utf-8'))
    window = HeatTransfer()
    window.show()
    app.exec()
