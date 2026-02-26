# Greenhouse Thermodynamics Simulation

This repository contains a simple finite-difference thermodynamic simulation for an 8'x8' passive solar greenhouse. It models the thermal performance using water and sand as thermal mass, considering the solar gains during the day and conductive/convective heat losses.

## Setup Instructions

This setup is intended for a Linux workstation. You will need Python 3 installed.

1. **Navigate to the project directory**
   ```bash
   cd /home/darin/.gemini/antigravity/playground/spectral-galaxy/greenhouse_sim
   ```

2. **Create a virtual environment (if not already created)**
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```

3. **Install dependencies**
   ```bash
   pip install numpy pyqtgraph PySide6
   ```

4. **Run the Dashboard**
   ```bash
   python phase3_driver.py
   ```

## Included Files
- `simulation.py`: The core physics engine containing the `GreenhouseModel`.
- `phase3_driver.py`: The PySide6 PyQtGraph application that runs the simulation and visualizes the 72-hour temperature curves.

## Mathematical Model Documentation

\section{Physical Parameters}
The simulated greenhouse is 8' x 8' footprint with an average height of 7', yielding an air volume of approximately $448\, \text{ft}^3$.
\begin{itemize}
    \item \textbf{Glazing}: Double pane polycarbonate with a $1"$ air gap. Estimated $U$-value $= 0.4\, \text{BTU}/(\text{hr}\cdot \text{ft}^2\cdot ^\circ\text{F})$ (R-2.5). South, East, and West walls.
    \item \textbf{Night Shutters}: Configurable R-value, default R-10 ($U = 0.1$). Automatically deployed when solar insolation drops to near zero.
    \item \textbf{North Wall \& Roof}: Insulated to R-20.
\end{itemize}

\section{Heat Transfer Equations}
The model uses an explicit finite difference method Euler integration:
$$ \Delta T_i = \frac{1}{C_i} \left( \sum Q_{\text{in}} - \sum Q_{\text{out}} \right) \Delta t $$
where $C_i$ is the thermal capacitance ($m_i c_{p,i}$) of the node, and $Q = U \cdot A \cdot \Delta T$ for conductive and convective transfer.

\subsection{Thermal Masses}
Two major thermal masses are provided in the model:
\begin{enumerate}
    \item \textbf{Water (55-gallon drums)}: Specific heat $c_p = 1.0\, \text{BTU}/(\text{lb}\cdot^\circ\text{F})$.
    \item \textbf{Sand (dry play sand)}: Specific heat $c_p = 0.2\, \text{BTU}/(\text{lb}\cdot^\circ\text{F})$.
\end{enumerate}
The model considers the surface area of each thermal mass exposed to the indoor air to calculate the convection rate $Q_{\text{mass}\to\text{air}} = U_{\text{conv}} \cdot A_{\text{exposed}} \cdot (T_{\text{mass}} - T_{\text{air}})$.

\subsection{Backup Heater}
A backup heater powered by a 2 $m^2$ solar array (simulated arbitrarily by battery size/available charge limitation if chosen) is engaged whenever $T_{\text{air}}$ drops below the configured setpoint. The energy required (in kWh) is tracked across the 72-hour simulation.
