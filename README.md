# Chat Application (CN Project)

**Topic:** Application Layer & Socket Programming

## Description
This project implements a simple chat application to demonstrate how the **Client-Server model** works in Computer Networks.

It uses **WebSockets** (running over TCP) to handle full-duplex communication. This ensures that the server can push messages to the client instantly, avoiding the need for polling. The main focus was to understand how sockets handle multiple connections and data framing.

## Technical Details
- **Protocol**: Uses JSON for message framing.
- **Architecture**: Asynchronous Server (using Python `asyncio`) to handle multiple clients at once.
- **Transport**: TCP (via WebSockets).

## Features
- Real-time messaging.
- Group creation (multicast-like behavior).
- In-memory storage (data is lost when server stops).

## How to Run
1. Install the requirements:
   ```bash
   pip install -r requirements.txt
   ```
2. Start the server:
   ```bash
   python3 server.py
   ```
3. Open `client.html` in your browser.

## Files
- `server.py`: The main server script.
- `handlers.py`: Handles the logic for messages.
- `models.py`: Classes for Users and Groups.
- `client.html`: The frontend.

## References
- Python `websockets` library docs.
- Course slides on TCP/IP.
