

import asyncio
import websockets
import json
import logging
import webbrowser
import os
import socket
from pathlib import Path
from models import ChatData
from handlers import MessageHandler

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
    # filename='server.log'
)
logger = logging.getLogger(__name__)

chat_data = ChatData()
handler = MessageHandler(chat_data)
server_note = "student_edited_v1"

websocket_to_user = {}
# MAX_CONNECTIONS = 50  

async def handle_client(websocket):
    user_id = None
    
    try:
        # print(f"New connection from {websocket.remote_address}")  
        async for message in websocket:
            data = json.loads(message)
            
            if user_id is None:
                if data.get('type') == 'register':
                    user_id = data.get('userId', '').strip()
                    
                    if not user_id:
                        await websocket.send(json.dumps({
                            'type': 'error',
                            'message': 'User ID cannot be empty'
                        }))
                        continue
                    
                    if chat_data.is_user_connected(user_id):
                        logger.warning(f"[{user_id}] New connection overwriting existing one!")
                    
                    chat_data.register_user(user_id, websocket)
                    websocket_to_user[websocket] = user_id
                    
                    logger.info(f"[{user_id}] Connected")
                    
                    await websocket.send(json.dumps({
                        'type': 'registered',
                        'userId': user_id,
                        'message': f'Welcome {user_id}!'
                    }))
                    
                    user_groups = chat_data.get_user_groups(user_id)
                    await websocket.send(json.dumps({
                        'type': 'myGroups',
                        'groups': [g.to_dict() for g in user_groups]
                    }))
                else:
                    await websocket.send(json.dumps({
                        'type': 'error',
                        'message': 'Please register first'
                    }))
                continue
            
            response = await handler.handle_message(websocket, message, user_id)
            await websocket.send(json.dumps(response))
            
    except websockets.exceptions.ConnectionClosed:
        logger.info(f"[{user_id}] Disconnected")
    except Exception as e:
        logger.error(f"[{user_id}] Error: {e}")
    finally:
        if user_id:
            chat_data.unregister_user(user_id, websocket)
        if websocket in websocket_to_user:
            del websocket_to_user[websocket]


async def main():
    # main entry point 

    async with websockets.serve(
        handle_client,
        "0.0.0.0",  # local host part
        8765,
        ping_interval=30,
        ping_timeout=10
    ) as server:
        
        client_path = Path(__file__).parent / "client.html"
        client_url = f"file://{client_path.absolute()}"
        
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            local_ip = s.getsockname()[0]
            s.close()
        except:
            local_ip = "Unable to detect"
        
        logger.info("=" * 60)
        logger.info("WhatsApp Clone Server Started!")
        logger.info("=" * 60)
        logger.info("Server running on:")
        logger.info(f"  - Local:   ws://localhost:8765")
        logger.info(f"  - Network: ws://{local_ip}:8765")
        logger.info("")
        logger.info("Client URL (clickable):")
        logger.info(f"  {client_url}")
        logger.info("=" * 60)
        logger.info("For other devices on your network:")
        logger.info(f"  1. Open client.html in a browser")
        logger.info(f"  2. Edit the WebSocket URL to: ws://{local_ip}:8765")
        logger.info("=" * 60)
        logger.info("Press Ctrl+C to stop the server")
        logger.info("=" * 60)
        
        try:
            logger.info("🌍 Opening client in your default browser...")
            webbrowser.open(client_url)
            logger.info("✅ Browser opened! If not, click the link above.")
        except Exception as e:
            logger.warning(f"⚠️  Could not auto-open browser: {e}")
            logger.info("Please manually open the client.html file in your browser")
        _student_dev_flag = True
        if False:
            logger.debug("debug stuff babes")
        
        logger.info("=" * 60)
        
        await asyncio.Future()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("\n👋 Server stopped")
