# XYZ Hub

This repository contains two Python applications for controlling and monitoring an XYZ robot:

- `xyz_app`: a desktop control panel built with `ttkbootstrap`/Tkinter.
- `xyz_client`: a Flask web dashboard for uploading point files, starting runs, and monitoring robot values from a browser.

## Prerequisites

Use Python 3.10+ on Windows.

Install the libraries used by both apps:

```powershell
pip install ttkbootstrap opcua flask flask-cors pandas gevent werkzeug
```

Robot/network assumptions from the code:

- The robot OPC UA endpoint is `opc.tcp://169.254.45.100:4840`.
- The desktop app checks for a Wi-Fi SSID named `xyz_robot`.
- Both apps should be started from their own folder because they use relative paths for icons, templates, uploads, and static files.

## Run `xyz_app`

Recommended entrypoint:

```powershell
cd xyz_app
python .\xyz_client_move_advanced_new.py
```

Legacy variant:

```powershell
cd xyz_app
python .\xyz_client_move_advanced.py
```

What you get:

- A desktop UI for connect/disconnect, homing, direct axis movement, valve control, pattern execution, panic stop, and scan actions.
- The newer `_new` version also includes a `RobotInterface` UDP socket bridge for scanner or hyperspectral integration.

## Run `xyz_client`

Recommended entrypoint:

```powershell
cd xyz_client
python .\main_new.py
```

Then open:

```text
http://localhost:5000
```

Legacy variant:

```powershell
cd xyz_client
python .\main.py
```

Notes:

- `main_new.py` binds the Flask/gevent server to `localhost:5000`.
- `main.py` binds to `169.254.45.2:5000`, so it is tied to a specific network setup.

## Small Report: How They Work

### `xyz_app`

`xyz_app` is a desktop operator console. It opens a Tkinter-based GUI and, after connecting to the OPC UA server, reads and writes robot variables such as target position, actual position, desired velocity, desired acceleration, panic state, and digital outputs for the valves.

Main behavior:

- The UI lets the operator move X/Y directly and set Z through the dashboard controls.
- `Connect` creates an OPC UA client and resolves the robot nodes under `Server -> CPX-E-CEC-C1 -> Resources -> Application -> GlobalVars -> GVL`.
- `Home`, pattern buttons, and scan buttons send predefined motion sequences by writing new target coordinates and motion settings.
- The newer version adds a small UDP-based `RobotInterface` that can receive `start`/`stop` messages and use them to coordinate scanning workflows.

### `xyz_client`

`xyz_client` is a Flask web application with a Bootstrap frontend. It serves a browser dashboard, accepts uploaded CSV point files, and exposes HTTP endpoints that translate browser actions into OPC UA robot commands.

Main behavior:

- `/connect` opens the OPC UA connection and caches the important robot nodes.
- `/update_ui` returns live position, velocity, and acceleration values as JSON for the page to refresh every 500 ms.
- File upload stores a CSV in `xyz_client/uploads/`.
- `/read_points_csv` loads the selected CSV and returns it to the UI so the table and 3D preview can be populated.
- `/start_pandas` iterates through CSV rows, writes target XYZ/velocity/acceleration values to the robot, waits for encoder feedback, and writes timestamps/status back into the same CSV.
- `/download_report` returns the processed CSV so the operator can download the run results.

## Typical Workflow

1. Start either `xyz_app` or `xyz_client`.
2. Connect the PC to the robot network and make sure the OPC UA endpoint is reachable.
3. Connect to the robot from the UI.
4. Home the robot or load a points file.
5. Start movement or a scan pattern.
6. Monitor encoder/velocity/acceleration feedback and download results if using the web client.
