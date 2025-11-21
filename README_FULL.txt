
CineLR7 Full-Auto Thermal Inspection Package (FINAL)
===================================================
Tailored package for iFlight CineLR 7" with Pixhawk 6C Mini and Raspberry Pi 5 companion.

Included:
- BOM_recommendations.txt
- Wiring_Diagram.txt
- mission_template.plan
- pi_mavlink_capture.py
- postprocess_pipeline.py
- opencv_build.sh
- pi_capture.service
- mount_pi_mlx90640_simple.stl

Quickstart (summary):
1. Assemble hardware per Wiring_Diagram.txt. Use mast for GPS and soft-mount Pixhawk.
2. Install OS and dependencies on Pi:
   sudo apt update && sudo apt install -y python3-pip python3-opencv python3-numpy python3-smbus libatlas-base-dev
   pip3 install pymavlink picamera2 mlx90640 reportlab rasterio
3. Test capture daemon on ground to ensure images and meta files are saved.
4. Plan mission in QGroundControl using mission_template.plan. Set center lat/lon and altitudes.
5. Fly mission; transfer captures to workstation and run postprocess_pipeline.py to generate mosaic and report.
