import sys
import numpy as np

# A QGuiApplication must exist before pyqtgraph is imported, because pyqtgraph 
# instantiates global QColor objects which will cause a segmentation fault in PySide6.
from PySide6.QtWidgets import QApplication
import PySide6
if not hasattr(PySide6, "__version__"):
    PySide6.__version__ = "unknown"

if not QApplication.instance():
    app_instance = QApplication(sys.argv)
else:
    app_instance = QApplication.instance()

import pyqtgraph as pg
from PySide6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, 
                               QHBoxLayout, QLabel, QSlider, QPushButton, QFormLayout, QComboBox, QCheckBox)
from PySide6.QtCore import Qt

from simulation import GreenhouseModel

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Greenhouse Thermodynamics Simulator")
        self.resize(1200, 800)

        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        layout = QHBoxLayout(main_widget)

        # Control Panel
        control_layout = QVBoxLayout()
        layout.addLayout(control_layout, 1)

        form_layout = QFormLayout()

        # Water Volume Slider
        self.water_slider = QSlider(Qt.Horizontal)
        self.water_slider.setRange(0, 500)
        self.water_slider.setValue(110) # 2 barrels default
        self.water_label = QLabel("110 gal")
        self.water_slider.valueChanged.connect(self.update_labels_and_run)
        form_layout.addRow("Water Volume:", self.water_slider)
        form_layout.addRow("", self.water_label)

        # Sand Volume Slider
        self.sand_slider = QSlider(Qt.Horizontal)
        self.sand_slider.setRange(0, 100)
        self.sand_slider.setValue(20) # 20 ft^3 default
        self.sand_label = QLabel("20 ft^3")
        self.sand_slider.valueChanged.connect(self.update_labels_and_run)
        form_layout.addRow("Sand Volume:", self.sand_slider)
        form_layout.addRow("", self.sand_label)

        # Shutter R-Value Slider
        self.shutter_slider = QSlider(Qt.Horizontal)
        self.shutter_slider.setRange(0, 20)
        self.shutter_slider.setValue(10)
        self.shutter_label = QLabel("R-10")
        self.shutter_slider.valueChanged.connect(self.update_labels_and_run)
        form_layout.addRow("Night Shutter R-Value:", self.shutter_slider)
        form_layout.addRow("", self.shutter_label)

        # High Temp
        self.high_temp_slider = QSlider(Qt.Horizontal)
        self.high_temp_slider.setRange(-20, 50)
        self.high_temp_slider.setValue(10)
        self.high_temp_label = QLabel("10 °F")
        self.high_temp_slider.valueChanged.connect(self.update_labels_and_run)
        form_layout.addRow("Daily High Temp:", self.high_temp_slider)
        form_layout.addRow("", self.high_temp_label)

        # Low Temp
        self.low_temp_slider = QSlider(Qt.Horizontal)
        self.low_temp_slider.setRange(-30, 40)
        self.low_temp_slider.setValue(-5)
        self.low_temp_label = QLabel("-5 °F")
        self.low_temp_slider.valueChanged.connect(self.update_labels_and_run)
        form_layout.addRow("Daily Low Temp:", self.low_temp_slider)
        form_layout.addRow("", self.low_temp_label)
        
        # Month Dropdown
        self.month_combo = QComboBox()
        self.month_combo.addItems(["November", "December", "January", "February", "March", "April"])
        self.month_combo.setCurrentText("January")
        self.month_combo.currentTextChanged.connect(self.update_labels_and_run)
        form_layout.addRow("Month:", self.month_combo)
        
        # Weather Dropdown
        self.weather_combo = QComboBox()
        self.weather_combo.addItems(["Sunny", "Light Clouds", "Partly Cloudy", "Mostly Cloudy", "Cloudy"])
        self.weather_combo.currentTextChanged.connect(self.update_labels_and_run)
        form_layout.addRow("Cloud Cover:", self.weather_combo)

        # Wind Speed
        self.wind_slider = QSlider(Qt.Horizontal)
        self.wind_slider.setRange(0, 50)
        self.wind_slider.setValue(5)
        self.wind_label = QLabel("5 mph")
        self.wind_slider.valueChanged.connect(self.update_labels_and_run)
        form_layout.addRow("Wind Speed:", self.wind_slider)
        form_layout.addRow("", self.wind_label)
        
        # Target Inside Temp
        self.target_slider = QSlider(Qt.Horizontal)
        self.target_slider.setRange(40, 90)
        self.target_slider.setValue(50)
        self.target_label = QLabel("50 °F")
        self.target_slider.valueChanged.connect(self.update_labels_and_run)
        form_layout.addRow("Target Inside Temp:", self.target_slider)
        form_layout.addRow("", self.target_label)

        # Ventilation Temp
        self.vent_slider = QSlider(Qt.Horizontal)
        self.vent_slider.setRange(70, 100)
        self.vent_slider.setValue(85)
        self.vent_label = QLabel("85 °F")
        self.vent_slider.valueChanged.connect(self.update_labels_and_run)
        form_layout.addRow("Ventilation Temp:", self.vent_slider)
        form_layout.addRow("", self.vent_label)
        
        # Infiltration (ACH)
        self.ach_slider = QSlider(Qt.Horizontal)
        self.ach_slider.setRange(0, 30) # 0.0 to 3.0
        self.ach_slider.setValue(5) # 0.5 default
        self.ach_label = QLabel("0.5 ACH")
        self.ach_slider.valueChanged.connect(self.update_labels_and_run)
        form_layout.addRow("Infiltration (ACH):", self.ach_slider)
        form_layout.addRow("", self.ach_label)

        # Circulation Fan (CFM)
        self.cfm_slider = QSlider(Qt.Horizontal)
        self.cfm_slider.setRange(0, 1500)
        self.cfm_slider.setValue(500)
        self.cfm_label = QLabel("500 CFM")
        self.cfm_slider.valueChanged.connect(self.update_labels_and_run)
        form_layout.addRow("Circulation Fan (CFM):", self.cfm_slider)
        form_layout.addRow("", self.cfm_label)
        
        # Heater Toggle
        self.heater_checkbox = QCheckBox("Backup Heater Enabled")
        self.heater_checkbox.setChecked(True)
        self.heater_checkbox.stateChanged.connect(self.update_labels_and_run)
        form_layout.addRow("", self.heater_checkbox)

        control_layout.addLayout(form_layout)
        
        self.stats_label = QLabel("Heater Energy Used: 0 kWh")
        control_layout.addWidget(self.stats_label)
        
        control_layout.addStretch()

        # Plot Panel
        self.plot_widget = pg.PlotWidget(title="72-Hour Temperature Simulation")
        self.plot_widget.setLabel('left', 'Temperature', units='°F')
        self.plot_widget.setLabel('bottom', 'Time', units='Hours')
        self.plot_widget.addLegend()
        self.plot_widget.showGrid(x=True, y=True)
        
        self.curve_air = self.plot_widget.plot(pen='r', name="Inside Air")
        self.curve_water = self.plot_widget.plot(pen='b', name="Water Mass")
        self.curve_sand = self.plot_widget.plot(pen=pg.mkPen(color=(210, 180, 140), width=2), name="Sand Mass")
        self.curve_glazing = self.plot_widget.plot(pen='c', name="Glazing")
        self.curve_out = self.plot_widget.plot(pen='w', name="Outside Air")
        self.curve_target = self.plot_widget.plot(pen=pg.mkPen('y', style=Qt.DashLine), name="Target Temp")

        layout.addWidget(self.plot_widget, 3)

        # Initial run
        self.update_labels_and_run()

    def update_labels_and_run(self):
        # Update labels
        self.water_label.setText(f"{self.water_slider.value()} gal")
        self.sand_label.setText(f"{self.sand_slider.value()} ft^3")
        self.shutter_label.setText(f"R-{self.shutter_slider.value()}")
        self.high_temp_label.setText(f"{self.high_temp_slider.value()} °F")
        self.low_temp_label.setText(f"{self.low_temp_slider.value()} °F")
        self.wind_label.setText(f"{self.wind_slider.value()} mph")
        self.target_label.setText(f"{self.target_slider.value()} °F")
        self.vent_label.setText(f"{self.vent_slider.value()} °F")
        self.ach_label.setText(f"{self.ach_slider.value() / 10.0:.1f} ACH")
        self.cfm_label.setText(f"{self.cfm_slider.value()} CFM")

        # Run simulation
        self.run_simulation()

    def run_simulation(self):
        # Read parameters from UI
        water_vol = self.water_slider.value()
        sand_vol = self.sand_slider.value()
        shutter_r = self.shutter_slider.value()
        high_T = self.high_temp_slider.value()
        low_T = self.low_temp_slider.value()
        wind_speed = self.wind_slider.value()
        month = self.month_combo.currentText()
        weather = self.weather_combo.currentText()
        vent_T = self.vent_slider.value()
        ach = self.ach_slider.value() / 10.0
        circulation_cfm = self.cfm_slider.value()
        
        target_T_physics = self.target_slider.value() if self.heater_checkbox.isChecked() else None

        model = GreenhouseModel(
            water_volume_gal=water_vol,
            sand_volume_ft3=sand_vol,
            shutter_r_value=shutter_r,
            target_temp_f=target_T_physics,
            vent_temp_f=vent_T,
            ach=ach,
            circulation_cfm=circulation_cfm
        )

        # Simulation settings
        hours = 72
        dt = 0.01 # 0.6 mins per step (prevents Euler instability since C_air is small)
        steps = int(hours / dt)
        
        time_arr = np.linspace(0, hours, steps)
        t_air = np.zeros(steps)
        t_water = np.zeros(steps)
        t_sand = np.zeros(steps)
        t_glazing = np.zeros(steps)
        t_out = np.zeros(steps)
        
        # Always draw target line at the UI slider's value for visual reference
        t_target = np.full(steps, self.target_slider.value())

        weather_mult = {
            "Sunny": 1.0,
            "Light Clouds": 0.8,
            "Partly Cloudy": 0.6,
            "Mostly Cloudy": 0.4,
            "Cloudy": 0.2
        }.get(weather, 1.0)

        # Hardcoded Solar Dictionary
        solar_data = {
            "November": {"Sunrise": 7.25, "Sunset": 16.75, "Peak_Angle": 25.0},
            "December": {"Sunrise": 7.75, "Sunset": 16.25, "Peak_Angle": 19.0},
            "January": {"Sunrise": 7.50, "Sunset": 16.50, "Peak_Angle": 22.0},
            "February": {"Sunrise": 6.75, "Sunset": 17.25, "Peak_Angle": 30.0},
            "March": {"Sunrise": 6.00, "Sunset": 18.00, "Peak_Angle": 41.0},
            "April": {"Sunrise": 5.25, "Sunset": 18.75, "Peak_Angle": 53.0}
        }
        month_data = solar_data.get(month, solar_data["January"])
        sunrise = month_data["Sunrise"]
        sunset = month_data["Sunset"]
        peak_angle = month_data["Peak_Angle"]
        sunlight_hours = sunset - sunrise
        peak_sun_time = sunrise + (sunlight_hours / 2.0)

        for i in range(steps):
            t = time_arr[i]
            
            # Weather Model
            # High temp at 3pm (t=15, 39, 63), Low temp at 3am (t=3, 27, 51)
            amplitude = (high_T - low_T) / 2.0
            baseline = (high_T + low_T) / 2.0
            current_T_out = baseline - amplitude * np.cos(2 * np.pi * (t - 3) / 24)
            
            # Solar Insolation Model (BTU/hr-ft^2)
            time_of_day = t % 24
            solar = 0.0
            if sunrise <= time_of_day <= sunset:
                # Max insolation around solar noon, modulated by cloud cover
                # Base maximum solar radiation intensity hitting ground without angle scaling: ~250 BTU/hr-ft^2 
                solar = 250.0 * weather_mult * np.sin(np.pi * (time_of_day - sunrise) / sunlight_hours)
                
            model.step(dt, current_T_out, solar, wind_speed_mph=wind_speed, peak_angle_deg=peak_angle)
            
            # Record
            t_air[i] = model.T_air
            t_water[i] = model.T_water
            t_sand[i] = model.T_sand
            t_glazing[i] = model.T_glazing
            t_out[i] = current_T_out

        # Update Plots
        self.curve_air.setData(time_arr, t_air)
        self.curve_water.setData(time_arr, t_water)
        self.curve_sand.setData(time_arr, t_sand)
        self.curve_glazing.setData(time_arr, t_glazing)
        self.curve_out.setData(time_arr, t_out)
        self.curve_target.setData(time_arr, t_target)
        
        # Update Stats
        self.stats_label.setText(f"Heater Energy Used (72h): {model.heater_kwh:.2f} kWh")

if __name__ == "__main__":
    window = MainWindow()
    window.show()
    sys.exit(app_instance.exec())

