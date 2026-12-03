# The Culinary Collective
## Apple Juice Production Line — Digital Twin Simulation

**Schneider Electric Schmoooth Automators Challenge — Deliverable 2**

**Industry Challenge:** Smart Manufacturing  
**Project Type:** Food and Beverage Manufacturing Simulation  
**Team:** The Culinary Collective  
**Development Status:** Preliminary Working Prototype (Demo Draft)

---

## 1. Project Overview

The Culinary Collective is developing a digital twin simulation of an automated apple juice manufacturing facility. The project demonstrates how manufacturing data, process monitoring, and operator decision-making can be combined to improve production efficiency, reduce product waste, and identify equipment problems.

The simulation follows apples from their arrival at the facility through washing, crushing, pressing, juice storage, filtration, pasteurization, and bottle filling.

The system uses Python to simulate manufacturing equipment, Flask to provide a communication interface, and Node-RED to display the production process through an interactive Human-Machine Interface (HMI).

Future development will incorporate artificial intelligence to analyze time-series production data, identify potential equipment faults, and recommend corrective actions to operators.

### Project Objectives

- Simulate an apple juice production process from receiving through bottling.
- Monitor equipment states, material inventories, and production performance.
- Maintain conservation of mass throughout the manufacturing process.
- Provide a live HMI for visualizing the production line.
- Establish communication between Python and Node-RED.
- Develop a foundation for AI-based fault detection and operator decision support.

---

## 2. System Architecture

The current prototype uses three primary technologies:

**Python Production Simulation**

Simulates the physical behavior of manufacturing equipment, including material processing, equipment capacities, storage tank inventories, and bottle production.

**Flask REST API**

Provides communication between the Python simulation and external applications. The API allows Node-RED to retrieve simulation data and send basic operating commands.

**Node-RED HMI**

Provides an interactive interface for observing the manufacturing process, monitoring production measurements, and displaying equipment information.

### Current Architecture

```text
                  APPLE JUICE PRODUCTION SYSTEM
                              |
                              v
                  Python Simulation (V2)
                              |
                  Equipment and Process Data
                              |
                              v
                       Flask REST API
                       127.0.0.1:5000
                              |
                 +------------+------------+
                 |                         |
                 v                         v
           JSON Status Data         Control Commands
                 |                         |
                 v                         |
              Node-RED HMI ----------------+
              127.0.0.1:1880
                 |
                 v
         Production Visualization
         Equipment Monitoring
         Production Information
```

The Python simulation is responsible for enforcing equipment operating conditions. Node-RED communicates with the simulation through HTTP requests rather than directly modifying equipment variables.

The current prototype does not use EcoStruxure Automation Expert (EAE).

---

## 3. Manufacturing Equipment

The simulation includes nine interconnected manufacturing components.

| Equipment ID | Equipment | Function |
|---|---|---|
| RC-01 | Apple Receiving | Receives and supplies apples to the production process. |
| WS-01 | Apple Washer | Washes apples and separates rejected material. |
| CR-01 | Apple Crusher | Crushes washed apples into mash. |
| PR-01 | Juice Press | Extracts juice from apple mash and separates pomace. |
| TK-01 | Raw Juice Tank | Stores raw juice before filtration. |
| FL-01 | Juice Filter | Filters raw juice and retains separated material. |
| HX-01 | Pasteurizer | Simulates thermal treatment and diversion of juice outside configured conditions. |
| TK-02 | Processed Juice Tank | Stores qualified processed juice before filling. |
| FM-01 | Bottle Filling Machine | Fills bottles and identifies accepted or rejected fills. |

### Production Sequence

```text
Apple Receiving (RC-01)
        |
        v
Apple Washing (WS-01)
        |
        v
Apple Crushing (CR-01)
        |
        v
Juice Pressing (PR-01)
        |
        +----> Pomace / Solid Waste
        |
        v
Raw Juice Storage (TK-01)
        |
        v
Juice Filtration (FL-01)
        |
        +----> Retained Filter Material
        |
        v
Pasteurization (HX-01)
        |
        +----> Diverted Juice
        |
        v
Processed Juice Storage (TK-02)
        |
        v
Bottle Filling (FM-01)
        |
        +----> Accepted Bottles
        |
        +----> Rejected Bottles
```

Material is transferred between equipment according to the simulation's processing capacities and available inventories.

---

## 4. Implemented Simulation Features

### Equipment Processing

Each piece of equipment has an independent Python implementation. Equipment models include configured processing capacities, state information, and material processing behavior.

### Material Conservation

The simulation tracks material throughout the production process, including:

- Unprocessed apples
- Clean apples
- Apple mash
- Raw and processed juice
- Washer rejects
- Crusher losses
- Press pomace
- Filter-retained material
- Diverted juice
- Accepted bottled juice
- Rejected bottled juice

A production mass-balance test verifies that material entering the simulated system is accounted for in the resulting inventories and output streams.

### Storage Tank Monitoring

The raw and processed juice tanks maintain their available liquid inventories.

The processed juice tank also enforces a minimum filling-level requirement before juice can be supplied to the bottle filler.

### Bottle Filling

The bottle filler uses configurable bottle size, filling rate, and acceptable filling tolerance.

The simulation tracks completed, accepted, and rejected bottles, along with the corresponding dispensed liquid volumes.

### Equipment State Monitoring

The production controller supports starting, stopping, and pausing the simulation. Individual equipment components expose operating information for monitoring and testing.

---

## 5. Flask Communication Interface

The Flask bridge provides a REST API for accessing simulation data and controlling the production process.

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/health` | Verify that the simulation API is available. |
| GET | `/api/status` | Retrieve current simulation and equipment status information. |
| POST | `/api/start` | Start the production simulation. |
| POST | `/api/stop` | Stop the production simulation. |

The Flask development server operates locally at:

`http://127.0.0.1:5000`

The primary monitoring endpoint is:

`http://127.0.0.1:5000/api/status`

The API provides JSON-formatted information to Node-RED.

---

## 6. Node-RED Human-Machine Interface

The Node-RED dashboard provides a visual representation of the apple juice manufacturing process.

The current HMI design uses a horizontal production-line layout showing the movement of materials through the manufacturing equipment.

The interface includes animated equipment representations, tank-level indicators, equipment information, and production counters.

### HMI Features

- Production-line visualization
- Equipment operating status
- Animated process representation
- Raw and processed juice tank levels
- Completed bottle counts
- Accepted and rejected bottle counts
- Selected equipment information
- Production activity information

Node-RED retrieves current data from the Flask API using HTTP requests.

Some equipment animations are visual representations of operation and are not yet synchronized with individual material-flow measurements.

---

## 7. Testing and Validation

The prototype uses Python's built-in `unittest` framework.

Testing includes equipment-level behavior, equipment integration, capacity restrictions, filling operations, and material conservation.

**Current Validation Results:**

- 60 automated tests passing
- Individual equipment models tested
- Tank capacity restrictions tested
- Bottle filling and rejection behavior tested
- Equipment integration tested
- Conservation of mass verified

The simulation's material-balance validation accounts for material retained in equipment, stored in tanks, discarded as waste, diverted from processing, and transferred into bottles.

These tests validate the implemented simulation logic. They do not establish that the model has been calibrated against measurements from a physical industrial facility.

---

## 8. Current Limitations

The prototype is a digital simulation rather than a connection to physical manufacturing equipment.

Current limitations include:

- Simplified equipment behavior and processing assumptions.
- Simulated temperature treatment without validation of commercial food-safety requirements.
- A limited representation of manufacturing sensors, motors, pumps, and valves.
- Equipment animations that are not yet fully connected to individual process-flow measurements.
- No completed AI-based fault recommendation system.
- No fully implemented operator decision and maintenance-resolution workflow.
- No automated capping, labeling, or final packaging simulation.

These limitations will guide the next development phases.

---

## 9. Planned Development

The next phase of the project will focus on collecting simulation data, detecting abnormal operating conditions, and supporting operator decisions through the HMI.

### Time-Series Data Collection

Develop JSON and CSV exports containing equipment status, sensor measurements, production quantities, fault information, and timestamps.

### Fault Simulation

Introduce equipment problems such as bottle underfilling, filter restrictions, temperature deviations, and interruptions to material flow.

### AI Fault Recommendations

Analyze historical and current production measurements using machine-learning techniques to detect abnormal conditions and recommend corrective actions.

### Human-in-the-Loop Decisions

Expand Node-RED to display fault recommendations and allow operators to approve, defer, or acknowledge corrective actions.

### Performance Evaluation

Compare production scenarios to evaluate changes in downtime, rejected product, throughput, and waste.

---

## 10. Repository and Demo Organization

The Deliverable 2 submission package is organized as follows:

```text
deliverable_2_demo/
├── README.md
├── DEMO_INSTRUCTIONS.md
├── requirements.txt
├── main.py
├── config/
│   └── equipment.json
├── simulation/
│   ├── production_line.py
│   ├── bridge.py
│   └── equipment/
├── tests/
├── node_red/
│   └── flows.json
└── evidence/
```

The exact contents of the submission package reflect the files included with the working prototype.

For installation instructions, software requirements, startup commands, and demonstration procedures, see `DEMO_INSTRUCTIONS.md`.

---

## 11. Project Summary

The Culinary Collective has developed a preliminary digital twin of an apple juice manufacturing line, integrating nine simulated equipment components into a complete manufacturing process.

The prototype demonstrates equipment processing, material inventory management, bottle production, mass conservation, automated testing, and communication with a Node-RED HMI through a Flask API.

The next development stage will extend this foundation into a fault-monitoring and decision-support system capable of analyzing production data, presenting recommendations, and recording operator responses.

**Current Status:** Preliminary functional simulation and HMI prototype.

