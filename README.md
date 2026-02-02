# Distributed Systems

A Python-based distributed systems implementation featuring node discovery, leader election, heartbeat monitoring, and multicast communication.

## Features

- **Node Discovery**: Automatic discovery of nodes in the network
- **Leader Election**: Implements distributed leader election algorithm
- **Heartbeat Monitoring**: Continuous health monitoring of nodes
- **Multicast Communication**: Network communication via multicast
- **GUI Interface**: User-friendly graphical interface for system management
- **State Management**: Centralized state tracking across nodes

## Project Structure

```
ds/
├── config.py          # Configuration settings
├── discovery.py       # Node discovery mechanism
├── election.py        # Leader election algorithm
├── gui.py            # GUI interface
├── heartbeat.py      # Heartbeat monitoring
├── multicast.py      # Multicast communication
├── node.py           # Node implementation
├── peer.py           # Peer management
├── state.py          # State management
└── utils.py          # Utility functions
```

## Requirements

- Python 3.8+
- tkinter (for GUI)

## Installation

```bash
git clone https://github.com/kanakpandit17/Distributed-Systems.git
cd Distributed-Systems
```

## Usage

Run the application with:

```bash
python gui.py
```

Or start a node with:

```bash
python node.py
```

## Components

### Node (`node.py`)
- Core node implementation
- Manages node state and communication

### Discovery (`discovery.py`)
- Discovers other nodes in the network
- Maintains peer list

### Election (`election.py`)
- Implements leader election algorithm
- Selects and maintains leader node

### Heartbeat (`heartbeat.py`)
- Monitors node health
- Detects node failures

### Multicast (`multicast.py`)
- Handles multicast communication
- Broadcasts messages across nodes

### GUI (`gui.py`)
- Graphical interface for system control
- Real-time monitoring and management

## Configuration

Edit `config.py` to customize:
- Network parameters
- Timeouts
- Multicast settings
- Port numbers

## Algorithm Details

### Leader Election
The system implements a distributed leader election algorithm that:
- Selects a leader based on node priority
- Handles leader failures automatically
- Maintains election state across nodes

### Heartbeat Protocol
- Periodic health checks between nodes
- Configurable timeout intervals
- Automatic failure detection and recovery

## Architecture

The system is built on a peer-to-peer architecture with:
- Decentralized node discovery
- Distributed state management
- Fault tolerance mechanisms
- Multicast-based communication

## Testing

To test the system:
```bash
# Start multiple nodes
python node.py --id 1
python node.py --id 2
python node.py --id 3
```

## Contributing

Contributions are welcome! Feel free to submit issues and pull requests.

## Troubleshooting

- **Nodes not discovering**: Check network connectivity and firewall settings
- **GUI not launching**: Ensure tkinter is installed (`python -m tkinter`)
- **Multicast issues**: Verify multicast is enabled on your network


## Author

Kanak Pandit