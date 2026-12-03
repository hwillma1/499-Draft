## Project Overview

The Culinary Collective's Apple Juice Production Line Demo is a simulated industrial beverage manufacturing system designed to demonstrate production monitoring, equipment control, and operational visibility. 

This prototype uses Python to simulate equipment process and behavior, including storage tanks, pumps, valves, flow measurements, pressure sensors, and bottle filling operations.

A Flask application provides an interface with the Python simulation and a Node-RED human-machine interface(HMI). Through the dashboard, operators can start and stop production while monitoring equipment conditions and live production KPIs.

This project is being developed to investigate how industrial automation, process monitoringm and data-driven recommendations can help operators identify equipment problems and respond more effectively. 

Future development will incorporate the EcoStruxure automation Expert (EAE), IEC 61499 function blocks, and AI assisted fault recommendations to demonstrate a more complete industrial automation feedback loop.

## System Architecture

The Apple Juice Production Line Prototype is built using Python, Flask, Node-RED, and FlowFuse Dashboard 2.0. The system separates process simulation, API communication, and operator visualization

**Python Simulation**: 
The production simulation is implemented in `simulation/bridge.py`.

The AppleJuiceLine class is responsible for maintaining the simulated production line's operating state and processing changes over time. The file contains a Config class for simulation parameters, a `command()` method for handling operating commands, and a `step()` method for advancing the simulation. 

The simulation models the behavior, at a currently very rudimentary level, of beverage production equipment, including storage tanks, pumps, valves, sensors, and bottle filling operations. Equipment conditions are calculated within the simulation rather than collected from physical machinery. 

**Flask Communication Layer**: The Flask application, implemented in `simulation/bridge.py`, provides HTTP endpoints for retrieveing production information and issuing operator commands. This API runs locally on port 5000 and communicates with the Python simulation.

- GET /api/status — Retrieves the current production status and equipment measurements.

- POST /api/start — Requests that the production line start.

- POST /api/stop — Requests that the production line stop.

The bridge uses a separate Python thread to advance the simulation while the Flask application is handling the incoming requests. A threading lock is included to coordinate access to shared simulation data. 

**Node-RED and FlowFuse Dashboard**: Node-RED communicates with the Flask API using HTTP requests and JSON responses. Node-RED provides the operator interface for starting and stopping the production procedures. The FlowFuse dashboard displays live equipment measurements and production KPIs using datat that was obtained from the Flask API.

**System Communication**: The primary communication sequence is as follows: 

1. The Python simulation calculates equipment conditions and updates its operating state.

2. Flask provides the current simulation status through its API.

3. Node-RED retrieves the data and updates the dashboard.

4. The operator issues a production command through the dashboard.

5. Node-RED sends the command to Flask, which passes the requested action to the simulation.


**Data Collection**: The project includes functionality intended to preserve simulation measurements in JSON format for subsequent analysis. The specific logging mechanism and storage location will be documented after code verification.

**Planned EAE and AI Integration**: Future development will connect EcoStruxure Automation Expert and IEC 61499 function blocks with the simulation and introduce AI-assisted equipment fault analysis. These components are intended to support faster fault identification, operator recomendations, and reduced production downtime.

## Software Requirements
The Apple Juice Production Line Demo uses Python, Flask, Node-RED, and FlowFuse Dashboard 2.0 to simulate industrial beverage manufacturing operations and display real-time equipment measurements. 

**Required Software**
- Python version 3.14.2, this is to execute the production simulation
- Flask version 3.1.3, this provides communicates with the API.
- Node.js version 24.22.1, is a JavaScript runtime for Node-RED 
- npm version 11.19.1, this installs the Node-RED dependencies
- Node-RED version 5.0.9, this executes the automation and communication flows
- FlowFuse Dashboard version 1.34.0, this displays the HMI, sensor measurements, and KPIs. 

These are the current development environment versions used by the project. Reviewers should use these versions where practical to reproduce the tested.

**Python Dependencies**:
Python packages are defined in `requirements.txt`:

- blinker==1.9.0
- click==8.5.0
- Flask==3.1.3
- itsdangerous==2.2.0
- Jinja2==3.1.6
- MarkupSafe==3.0.4
- Werkzeug3.1.9

These depencies can be installed automatically using `setup_demo.bat`.

**Node-RED Dependencies**
Node-RED and FlowFuse Dashboard dependencies are specified in `node_red/package.json` and `node_red/package-lock.json`.

The setup script installs the required dependencies through npm.

**Operating System**
The demonstration is configured for Windows and includes Windows batch scripts for installation and startup.

**Optional Software**
Schneider Electric EcoStruxure Automation Expert (EAE) is planned for future integration using IEC 61499 function blocks. EAE is not required for running the current Python and Node-RED demonstration.

**Additional Requirements**
An internet connection is needed for the initial installation of Python and Node-RED packages. A web browser is required to access the dashboard. Once installed, the simulation and dashboard communicate locally through the computer's loopback interface.