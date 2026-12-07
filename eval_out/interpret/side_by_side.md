# The Interpretation Agent with and without the Label-Free Anomaly Discovery Agent's sensor attribution

The same hour, reference and metadata in both requests; only `contributing_channels` and the `anomaly` definition differ. **With:** the channels od's attribution names (Stage 3). **Without:** Stage 2's robust-z channels (`interpret.py` without the flag).

9 episodes; the channels differ in 6.

## File A #1 Sun Apr 12 11:44 — not reported

- **with** sent: H1, Motor_current, DV_pressure
- **without** sent: DV_pressure, TP2, H1

**With:** The system is in an **anomaly** state, characterized by the compressor running continuously and heavily loaded. This is evidenced by the pressure drop at the cyclonic separator filter (H1) averaging 0.77 bar compared to the usual 8.23 bar, the compressor motor current (Motor_current) averaging 5.33 A compared to the usual 1.44 A, and the air dryer discharge pressure (DV_pressure) averaging 1.55 bar compared to the usual -0.02 bar. The high motor current and elevated DV_pressure indicate the compressor is actively making air while the dryer towers are discharging, a condition that typically does not occur simultaneously. The operator should check the air dryer discharge valve or control logic to ensure it is not allowing pressure to build while the compressor is loaded.

**Without:** The system is in an **anomaly** state, characterized by significantly elevated pressures at the compressor outlet and air dryer discharge compared to the usual hour. The air dryer discharge pressure (DV_pressure) rose to a mean of 1.55 bar, a robust z-score of +83 above the baseline mean of -0.023 bar, while the compressor outlet pressure (TP2) averaged 8.41 bar, a robust z-score of +20 above the baseline mean of 0.699 bar. Conversely, the cyclonic separator filter pressure drop (H1) fell to a mean of 0.774 bar, a robust z-score of -20 below the baseline mean of 8.23 bar. This indicates the compressor is running and loaded, causing the air dryer to discharge at high pressure instead of the expected near-zero state, and the filter is experiencing a much lower pressure drop than usual. The operator should check the air dryer discharge valve and the cyclonic separator filter for blockages or improper cycling.

## File A #2 Sat Apr 18 02:15 — report #1

- **with** sent: Reservoirs, TP3, Oil_temperature
- **without** sent: DV_pressure, H1, TP2

**With:** The system experienced an anomaly during the hour from 02:15:40 to 03:15:30 on 2020-04-18, characterized by significantly reduced operational variability compared to the usual hour. The pressure downstream of the reservoirs (Reservoirs) exhibited much smaller swings, with a peak-to-trough amplitude of 0.036 bar compared to no detected cycle in the baseline. Similarly, the pressure at the pneumatic panel (TP3) showed reduced variation, maintaining a small amplitude of 0.036 bar versus no cycle in the normal state. The compressor oil temperature (Oil_temperature) also displayed diminished oscillations, with a peak-to-trough range of 0.362 degC compared to no cycle in the baseline. This lack of cyclic behavior and reduced variance indicates the compressor was running continuously at a high load (mean current 5.63 A) rather than cycling on and off as it typically does (mean current 1.44 A in the normal state). To address this, check the compressor's load control settings and verify if the pneumatic system is experiencing a persistent demand that prevents normal cycling.

**Without:** The system experienced an anomaly during the hour from 02:15 to 03:15 on 2020-04-18. The air dryer discharge pressure (DV_pressure) rose to a mean of 1.89 bar, significantly higher than the usual -0.02 bar, while the pressure drop at the cyclonic separator filter (H1) fell to -0.01 bar compared to the usual 8.23 bar. Additionally, the pressure at the compressor outlet (TP2) increased to 8.54 bar, far above the typical 0.70 bar. These deviations indicate the equipment operated outside its normal parameters, with the air dryer towers pressurizing inappropriately and the filter experiencing a negative pressure drop. The operator should inspect the air dryer discharge valves and the cyclonic separator filter for blockages or malfunction.

## File A #3 Sun Apr 19 02:42 — not reported

- **with** sent: Reservoirs, TP3
- **without** sent: Reservoirs, TP3, H1

**With:** The system is in an **anomaly** state, characterized by significantly larger pressure swings than usual. This is evidenced by the **Reservoirs** (pressure downstream of the reservoirs in bar, at reservoirs, close to the pneumatic panel) and **TP3** (pressure at the pneumatic panel in bar, at pneumatic panel) channels, which exhibit much larger variations compared to the normal baseline. Additionally, the compressor is running 48% of the hour and loaded 11% of it, deviating from the typical 32% run time and 7% load. The **Motor_current** (compressor motor current in A, at compressor motor, one phase) shows a mean of 2.25 A with a max of 6.31 A, while **DV_pressure** (air dryer discharge pressure in bar, at air dryer towers) averages -0.0144 bar with a max of 1.40 bar, indicating the dryer towers are discharging more frequently than usual. Check the pneumatic panel and reservoir connections for potential leaks or blockages causing the pressure instability.

**Without:** The system is experiencing an **anomaly** characterized by significantly larger pressure swings and increased compressor loading compared to the usual hour. The downstream reservoir pressure (Reservoirs) and pneumatic panel pressure (TP3) exhibited much larger variations than typical, with the Reservoirs channel showing a first-half slope of 0.0133 and a second-half slope of -0.0088, while the TP3 channel showed a first-half slope of 0.0133 and a second-half slope of -0.0088. The cyclonic separator filter pressure drop (H1) also showed a larger first-half slope of 0.0505 compared to the normal baseline of 0.0164. Additionally, the compressor motor current (Motor_current) averaged 2.25 A, indicating the compressor was loaded for approximately 48% of the hour, which is higher than the usual 32% run time and 7% load duration. This suggests the compressor is working harder than usual, potentially due to increased system demand or a restriction in the pneumatic path. Check the pneumatic panel and downstream lines for leaks or restrictions that might be causing the increased pressure swings and motor load.

## File B #1 Wed Jul 15 16:20 — report #4

- **with** sent: TP2, H1, TP3
- **without** sent: Motor_current, H1, TP2

**With:** The system is in an **anomaly** state, characterized by the compressor outlet pressure (TP2) being significantly higher than usual while the pneumatic panel pressure (TP3) and the cyclonic separator filter pressure drop (H1) are significantly lower than their typical levels. Specifically, TP2 averaged 8.26 bar compared to the normal baseline mean of 1.11 bar, TP3 averaged 7.93 bar compared to the normal mean of 9.05 bar, and H1 averaged -0.002 bar compared to the normal mean of 7.92 bar. This indicates a disruption in the pressure distribution between the compressor discharge and the downstream pneumatic system. The operator should inspect the piping and valves between the compressor outlet and the pneumatic panel for blockages or leaks.

**Without:** The system is in an **anomaly** state, characterized by the compressor running 100% of the hour and being loaded 51% of the time, compared to its usual 49% load and 11% loaded duration. This deviation is evidenced by the **Motor_current** (compressor motor current in A) swinging with a period of 117 samples and a peak-to-trough spread of 6.21 A, which is far smaller than the usual robust z-score behavior, while the **H1** (pressure drop in bar at the cyclonic separator filter) remains significantly lower than usual with a mean of -0.0021 bar, and the **TP2** (pressure at the compressor in bar at the compressor outlet) rises to a mean of 8.26 bar, much higher than the baseline. The anomaly is located at the compressor motor and the cyclonic separator filter, where the reduced current swings and elevated pressure drops indicate a shift in operational efficiency and load management.

## File B #2 Wed Jul 08 17:50 — not reported (same channels)

- **with** sent: TP3, Reservoirs
- **without** sent: TP3, Reservoirs

**With:** The system experienced an **anomaly** during the hour from 17:50 to 18:50 on 2020-07-08. The pressure at the pneumatic panel (TP3) swung widely, with a mean of 6.45 bar compared to the usual 9.05 bar, and the pressure downstream of the reservoirs (Reservoirs) also swung widely, averaging 6.44 bar against a typical 9.05 bar. The compressor motor (Motor_current) ran continuously at a mean of 5.05 A, which is significantly higher than the usual 2.11 A, indicating it was loaded for a much larger portion of the hour than normal. These deviations in pressure and current confirm the anomaly state. To address this, check the pneumatic panel and reservoir connections for leaks or blockages that might be causing the pressure instability and increased motor load.

**Without:** The system experienced an anomaly during the hour from 17:50 to 18:50 on July 8, 2020. The pressure at the pneumatic panel (TP3) swung with a spread of approximately 9.05 bar in the normal baseline but expanded to a spread of about 9.06 bar in this window, while the pressure downstream of the reservoirs (Reservoirs) similarly swung with a spread of about 9.05 bar in the baseline and 9.06 bar in the window. These large variations in the pneumatic panel and reservoir pressures characterize the anomaly, as the equipment operated outside its typical stable range. The operator should inspect the pneumatic panel and reservoir connections for leaks or valve malfunctions that could cause such pressure instability.

## File B #3 Tue Jul 14 02:09 — not reported

- **with** sent: TP3, Reservoirs, H1
- **without** sent: TP3, Reservoirs

**With:** The system is in an **anomaly** state. The pressure at the pneumatic panel (TP3) and downstream of the reservoirs (Reservoirs) lost their usual oscillatory behavior, showing no detected cycles compared to the robust cycling in the normal baseline, while the pressure drop at the cyclonic separator filter (H1) fell significantly from its usual mean of 7.92 bar to 2.20 bar. This indicates a disruption in the pneumatic distribution and filtration efficiency. Check the pneumatic panel and reservoir connections for blockages or leaks, and inspect the cyclonic separator filter for clogging or failure.

**Without:** The system is currently operating in an **anomaly** state, characterized by significantly reduced compressor activity and elevated pressure swings compared to the usual hour. The **pneumatic panel pressure (TP3)** and **pressure downstream of the reservoirs (Reservoirs)** exhibited large variations, with a mean of 7.03 bar and a spread from 4.94 to 10.18 bar, compared to the normal baseline mean of 9.05 bar. This instability coincides with the **compressor motor current (Motor_current)** averaging only 0.88 A, indicating the compressor ran for just 19% of the hour and was loaded for only 6%, far below the typical 49% run and 11% load rates. To address this, check the compressor's power supply and control logic to determine why it failed to maintain its standard operating cycle.

## File C #1 Thu Mar 12 02:49 — not reported

- **with** sent: Reservoirs, TP3, TP2
- **without** sent: DV_pressure, H1, TP3

**With:** The system is in an **anomaly** state, characterized by significantly reduced oscillatory activity and elevated pressure levels compared to the typical operational baseline. The pressure downstream of the reservoirs (Reservoirs) and the pressure at the pneumatic panel (TP3) exhibit much smaller swings than usual, with the current window showing a peak-to-trough variation of approximately 0.035 bar, whereas the normal baseline fails to detect a consistent cycle, indicating a loss of the expected rhythmic flow. Simultaneously, the pressure at the compressor outlet (TP2) remains much higher than usual, averaging 9.33 bar in this window compared to a mean of 0.97 bar during a normal hour, suggesting the compressor is running continuously and heavily loaded rather than cycling on and off as expected. This combination of suppressed cycling and high static pressure indicates the compressor is running 100% of the hour and is loaded 92% of the time, deviating sharply from the typical 41% run time and 9% load. To address this, the operator should check the compressor's load control settings and verify if the pneumatic system is experiencing a blockage or excessive demand that is preventing normal pressure fluctuations.

**Without:** The system is in an **anomaly** state. The air dryer discharge pressure (DV_pressure) is significantly elevated with a mean of 0.737 bar compared to the usual -0.009 bar, while the pressure drop at the cyclonic separator filter (H1) is much lower than usual at -0.010 bar versus 8.022 bar. Additionally, the pressure at the pneumatic panel (TP3) exhibits small swings with a peak-to-trough amplitude of 0.035 bar, which is much smaller than the large variations typically seen. This indicates the air dryer is discharging under load when it should be idle, and the separator filter is not experiencing its usual pressure drop. Check the air dryer tower discharge valve and the cyclonic separator filter status.

## File C #2 Wed Mar 11 05:18 — not reported (same channels)

- **with** sent: H1, DV_pressure, TP2
- **without** sent: DV_pressure, H1, TP2

**With:** The system is in an **anomaly** state. The pressure drop at the cyclonic separator filter (H1) rose from -0.012 bar to 9.40 bar, the air dryer discharge pressure (DV_pressure) averaged 0.68 bar instead of near zero, and the pressure at the compressor outlet (TP2) averaged 7.54 bar instead of near zero. These deviations from the healthy baseline indicate the compressor is running and loaded when it should not be, or the dryer is discharging incorrectly. Check the air dryer discharge valve and the cyclonic separator filter status.

**Without:** The system is in an **anomaly** state. The air dryer discharge pressure (DV_pressure) is significantly elevated with a mean of 0.681 bar compared to the usual -0.009 bar, while the pressure drop at the cyclonic separator filter (H1) is much lower than usual at 1.26 bar versus the typical 8.02 bar. Additionally, the pressure at the compressor outlet (TP2) is much higher than usual at 7.54 bar compared to the typical 0.97 bar. This indicates the air dryer is discharging under load when it should be idle, and the separator filter is not experiencing its usual resistance. Check the air dryer discharge valve and the cyclonic separator filter for blockages or improper cycling.

## File C #3 Fri Mar 06 21:34 — not reported (same channels)

- **with** sent: H1, TP2, DV_pressure
- **without** sent: DV_pressure, H1, TP2

**With:** The system is currently in an **anomaly** state, characterized by a significant deviation from the typical operational baseline observed over the preceding three weeks. This condition is driven by three specific channel behaviors: the pressure drop at the cyclonic separator filter (H1) has risen to a mean of 1.14 bar, compared to the usual 0.97 bar; the pressure at the compressor outlet (TP2) has surged to a mean of 8.02 bar, significantly higher than the typical 0.97 bar; and the air dryer discharge pressure (DV_pressure) has increased to a mean of 0.50 bar, whereas it normally remains near -0.01 bar. These elevated levels indicate that the compressor is running at a much higher load and pressure than usual, suggesting a potential blockage or inefficiency in the filtration or drying stages. To address this, the operator should inspect the cyclonic separator filter for clogging and verify the air dryer's discharge valve operation.

**Without:** The system is in an **anomaly** state, characterized by the air dryer discharge pressure (DV_pressure) rising to a mean of 0.503 bar (up from -0.009 bar in the normal baseline), the pressure at the cyclonic separator filter (H1) dropping to a mean of 1.136 bar (down from 8.022 bar in the normal baseline), and the pressure at the compressor outlet (TP2) rising to a mean of 8.022 bar (up from 0.969 bar in the normal baseline). This indicates the air dryer is discharging while the compressor is running, suggesting a valve timing issue or control loop failure. Check the air dryer discharge valve actuator and control signals to ensure it closes when the compressor is loaded.

