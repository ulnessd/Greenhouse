import numpy as np

class GreenhouseModel:
    def __init__(self, water_volume_gal=55, sand_volume_ft3=20, shutter_r_value=10, target_temp_f=50, vent_temp_f=85, ach=0.5, circulation_cfm=500.0):
        self.water_gal = water_volume_gal
        self.sand_ft3 = sand_volume_ft3
        self.shutter_r = shutter_r_value
        self.target_temp = target_temp_f
        self.vent_temp = vent_temp_f
        self.ach = ach
        self.circulation_cfm = circulation_cfm

        # Areas (sq ft)
        self.A_glaze = 152.0 # South, East, West
        self.A_env = 123.0 # North wall, Roof
        self.A_sand = 40.0 # Exposed sand wall area
        
        # Estimate 1 drum (55 gal) has ~20 sq ft of exposed surface
        drums = self.water_gal / 55.0 if self.water_gal > 0 else 0
        self.A_water = drums * 20.0

        # Thermal Capacitances (BTU / °F)
        self.C_air = 8.06 # Volume = 448 ft^3
        self.C_water = self.water_gal * 8.34 * 1.0 # 8.34 lb/gal, 1.0 BTU/lb-F
        self.C_sand = self.sand_ft3 * 100.0 * 0.2 # 100 lb/ft^3, 0.2 BTU/lb-F
        self.C_glaze = 76.0 # Small mass to stabilize glazing temp

        # Heat Transfer Coefficients (BTU / hr-ft^2-°F)
        self.R_glaze_base = 2.5
        self.U_glaze_day = 1.0 / self.R_glaze_base # R-2.5 double pane
        self.U_glaze_night = 1.0 / (self.R_glaze_base + self.shutter_r)
        self.U_env = 1.0 / 20.0 # R-20 for roof/north wall
        self.U_in_film_light = 1.5 # Inside air to glazing/light walls
        self.U_in_film_mass = 0.5 # Lower convection rate for thermal mass to induce phase lag

        # State Variables (°F)
        self.T_air = 60.0 # Initial temp
        self.T_water = 60.0
        self.T_sand = 60.0
        self.T_glazing = 40.0

        self.heater_kwh = 0.0 # Track energy used (1 kWh = 3412 BTU)

    def step(self, dt_hours, T_out, solar_insolation, wind_speed_mph=0.0, peak_angle_deg=45.0):
        """
        solar_insolation: Base BTU/hr-ft^2 incident on glazing before angle scaling
        wind_speed_mph: miles per hour wind speed
        peak_angle_deg: The peak solar elevation angle for the given month
        """
        # Determine if night shutters are deployed
        shutters_deployed = solar_insolation <= 0.001
        
        # Base exterior U-values
        U_glaze_ext = self.U_glaze_night if shutters_deployed else self.U_glaze_day
        U_env_ext = self.U_env
        
        # Wind increases exterior convective heat transfer
        U_glaze_ext += wind_speed_mph * 0.005  # Glazing is highly affected by wind
        U_env_ext += wind_speed_mph * 0.001    # Insulated walls are less affected

        # 1. Solar Gains
        # Assume 70% transmittance through glazing
        # Scale the incident radiation by the cosine of the angle of incidence on a vertical South Wall
        # Angle of incidence = 90 - peak_angle_deg
        angle_of_incidence_rad = np.radians(90.0 - peak_angle_deg)
        vertical_incident_solar = solar_insolation * np.cos(angle_of_incidence_rad)
        
        transmittance = 0.70
        solar_transmitted = vertical_incident_solar * self.A_glaze * transmittance
        
        Q_solar_air = solar_transmitted * 0.85 # 85% absorbed by air/light structures (faster reaction)
        Q_solar_water = solar_transmitted * 0.10 # 10% absorbed by front of water drums
        Q_solar_sand = solar_transmitted * 0.05 # 5% absorbed by sand wall

        # 2. Convection / Conduction Heat Flows (Q = UA * Delta T)
        # Positive Q means heat flows INTO the first node
        Q_glaze_out = U_glaze_ext * self.A_glaze * (self.T_glazing - T_out)
        Q_air_glaze = self.U_in_film_light * self.A_glaze * (self.T_air - self.T_glazing)
        Q_air_env = U_env_ext * self.A_env * (self.T_air - T_out)
        
        # Infiltration heat loss/gain (BTU/hr)
        # ACH represents full volume air replacements per hour
        Q_infil_air = self.ach * self.C_air * (self.T_air - T_out)
        
        # Forced Convection multiplier (Dynamic CFM)
        # 1. Total volume of greenhouse approx 450 cubic feet
        # 2. Turnovers per min = CFM / 450
        # 3. Dynamic Multiplier = 1 + 2 * Turnovers
        turnovers_per_min = self.circulation_cfm / 450.0
        convection_multiplier = 1.0 + (2.0 * turnovers_per_min)
        U_film_mass_active = self.U_in_film_mass * convection_multiplier
        
        Q_water_air = U_film_mass_active * self.A_water * (self.T_water - self.T_air)
        Q_sand_air = U_film_mass_active * self.A_sand * (self.T_sand - self.T_air)

        # 3. Heater Logic (Exact calculation to prevent fuzzy line)
        Q_heater = 0.0
        # Only run heater if the target temp is set (we will pass None or a special value if it's off)
        if self.target_temp is not None and self.T_air < self.target_temp:
            # Calculate exactly how much heat is needed to bring T_air to target_temp in one time step (dt_hours)
            # The heat needed is: Q_required = (target_temp - T_air) * C_air / dt_hours
            # But we also have to offset the other heat flows happening in this time step.
            # dT_air * C_air / dt = Q_in - Q_out
            # (target_temp - T_air) * C_air / dt = Q_solar_air + Q_heater + Q_water_air + Q_sand_air - Q_air_glaze - Q_air_env
            
            Q_required = (self.target_temp - self.T_air) * self.C_air / dt_hours
            Q_required -= (Q_solar_air + Q_water_air + Q_sand_air - Q_air_glaze - Q_air_env)
            
            # Max heater capacity is 1500W * 3.412 BTU/Wh = ~5118 BTU/hr
            MAX_HEATER_BTU_HR = 5118.0
            
            Q_heater = max(0.0, Q_required)
            Q_heater = min(Q_heater, MAX_HEATER_BTU_HR)
            
            # The bug: Phase 4 deleted the heater_kwh accumulation line. Restoring it.
            self.heater_kwh += (Q_heater * dt_hours) / 3412.14
            
        # 4. Update Temperatures (Explicit Euler)
        # Net heat entering the inside air:
        # Note: Q_infil_air is heat leaving the air, Q_air_glaze and Q_air_env are also leaving the air
        dT_air = (Q_solar_air + Q_heater + Q_water_air + Q_sand_air - Q_air_glaze - Q_air_env - Q_infil_air) * dt_hours / self.C_air
        
        # Guard against zero division if mass is 0
        if self.C_water > 0:
            dT_water = (Q_solar_water - Q_water_air) * dt_hours / self.C_water
        else:
            dT_water = 0
            
        if self.C_sand > 0:
            dT_sand = (Q_solar_sand - Q_sand_air) * dt_hours / self.C_sand
        else:
            dT_sand = 0

        dT_glazing = (Q_air_glaze - Q_glaze_out) * dt_hours / self.C_glaze

        self.T_air += dT_air
        
        # State Clamping for Ventilation Cooling
        if self.T_air > self.vent_temp:
            self.T_air = self.vent_temp

        self.T_water += dT_water
        self.T_sand += dT_sand
        self.T_glazing += dT_glazing
