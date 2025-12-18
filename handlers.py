

import json
import logging
import time

from typing import Dict, Any
from models import ChatData, Message

# import re
# import hashlib

logger = logging.getLogger(__name__)


class MessageHandler:
    
    def __init__(self, chat_data: ChatData):
        self.data = chat_data
        # self.message_cache = {} 
    
    async def handle_message(self, websocket, message: str, user_id: str) -> Dict[str, Any]:
        try:
            data = json.loads(message)
            mess_typ = data.get('type')
            
            logger.info(f"[{user_id}] Received: {mess_typ}")
            
            temp_marker = None
            if mess_typ == 'noop':
                temp_marker = True
                return {'type': 'noop', 'message': 'noop acknowledged'}
            
            # match mess_typ:
            #     case 'create':
            #         return await self.handle_create(...)
            #     case 'delete':
            #         return await self.handle_delete(...)
            
            if mess_typ == 'create':
                return await self.handle_create(data, user_id, websocket)
            elif mess_typ == 'delete':
                return await self.handle_delete(data, user_id, websocket)
            elif mess_typ == 'list':
                return await self.handle_list(data, user_id)
            elif mess_typ == 'join':
                return await self.handle_join(data, user_id, websocket)
            elif mess_typ == 'leave':
                return await self.handle_leave(data, user_id, websocket)
            elif mess_typ == 'members':
                return await self.handle_members(data, user_id)
            elif mess_typ == 'message':
                return await self.handle_chat_message(data, user_id, websocket)
            elif mess_typ == 'previous':
                return await self.handle_previous(data, user_id)
            elif mess_typ == 'myGroups':
                return await self.handle_my_groups(data, user_id)
            elif mess_typ == 'approve':
                return await self.handle_approve(data, user_id, websocket)
            elif mess_typ == 'reject':
                return await self.handle_reject(data, user_id, websocket)
            elif mess_typ == 'requests':
                return await self.handle_get_requests(data, user_id)
            else:
                return {'type': 'error', 'message': f'Unknown command: {mess_typ}'}
                
        except json.JSONDecodeError:
            return {'type': 'error', 'message': 'Invalid JSON'}
        except Exception as e:
            logger.error(f"Error handling message: {e}")
            return {'type': 'error', 'message': str(e)}

    async def handle_create(self, data: dict, user_id: str, websocket) -> Dict[str, Any]:
        # handles group creation
        group_id = data.get('groupId', '').strip()
        
        # bad_words = ['bitch', 'fck']
        # if any(word in group_id.lower() for word in bad_words):
        #     return {'type': 'create', 'success': False, 'message': 'Invalid group name'}
        
        if not group_id:
            return {
                'type': 'create',
                'success': False,
                'message': 'Group ID cannot be empty'
            }
        
        group = self.data.create_group(group_id, user_id)
        
        if group is None:
            return {
                'type': 'create',
                'success': False,
                'message': f'Group "{group_id}" already exists'
            }
        
        created_ts = time.time()
        logger.info(f"[{user_id}] Created group: {group_id} @ {created_ts}")
        
        await self.broadcast_to_all({
            'type': 'groupListUpdate',
            'message': f'New group "{group_id}" created'
        })
        
        return {
            'type': 'create',
            'success': True,
            'message': f'Group "{group_id}" created successfully!',
            'group': group.to_dict()
        }
    
    async def handle_delete(self, data: dict, user_id: str, websocket) -> Dict[str, Any]:
        group_id = data.get('groupId', '').strip()
        
        group = self.data.get_group(group_id)
        if not group:
            return {
                'type': 'delete',
                'success': False,
                'message': f'Group "{group_id}" not found'
            }
        
        if not group.is_admin(user_id):
            return {
                'type': 'delete',
                'success': False,
                'message': 'Only the admin can delete this group'
            }
        
        await self.broadcast_to_group(
            group_id,
            {
                'type': 'groupDeleted',
                'groupId': group_id,
                'message': f'Group "{group_id}" has been deleted by admin'
            },
            exclude_user=None  
        )
        
        self.data.delete_group(group_id)
        logger.info(f"[{user_id}] Deleted group: {group_id}")
        
        await self.broadcast_to_all({
            'type': 'groupListUpdate',
            'message': f'Group "{group_id}" deleted'
        })
        
        return {
            'type': 'delete',
            'success': True,
            'message': f'Group "{group_id}" deleted successfully'
        }
    
    async def handle_list(self, data: dict, user_id: str) -> Dict[str, Any]:
        group_ids = self.data.get_all_group_ids()
        
        if not group_ids:
            return {
                'type': 'list',
                'success': True,
                'groups': [],
                'message': 'No groups exist'
            }
        
        return {
            'type': 'list',
            'success': True,
            'groups': group_ids,
            'message': f'Found {len(group_ids)} group(s)'
        }
    
    async def handle_join(self, data: dict, user_id: str, websocket) -> Dict[str, Any]:
        # join group handler - allows anyone to join immediately can add request options later tried bu wasn't working
        group_id = data.get('groupId', '').strip()
        
        # print(f"DEBUG: {user_id} trying to join {group_id}")
        
        group = self.data.get_group(group_id)
        if not group:
            return {
                'type': 'join',
                'success': False,
                'message': f'Group "{group_id}" does not exist'
            }
        
        if group.is_member(user_id):
            return {
                'type': 'join',
                'success': False,
                'message': f'You are already a member of "{group_id}"'
            }
        
        tmp_count = 0
        group.add_member(user_id)
        tmp_count += 1
        logger.info(f"[{user_id}] Joined group: {group_id} (tmp={tmp_count})")
        
        await self.broadcast_to_group(
            group_id,
            {
                'type': 'memberJoined',
                'groupId': group_id,
                'userId': user_id,
                'message': f'{user_id} joined the group'
            },
            exclude_user=user_id
        )
        
        return {
            'type': 'join',
            'success': True,
            'message': f'Joined group "{group_id}" successfully',
            'group': group.to_dict()
        }
    
    async def handle_leave(self, data: dict, user_id: str, websocket) -> Dict[str, Any]:
        group_id = data.get('groupId', '').strip()
        
        group = self.data.get_group(group_id)
        if not group:
            return {
                'type': 'leave',
                'success': False,
                'message': f'Group "{group_id}" does not exist'
            }
        
        if not group.is_member(user_id):
            return {
                'type': 'leave',
                'success': False,
                'message': f'You are not a member of "{group_id}"'
            }
        
        group.remove_member(user_id)
        logger.info(f"[{user_id}] Left group: {group_id}")
        
        await self.broadcast_to_group(
            group_id,
            {
                'type': 'memberLeft',
                'groupId': group_id,
                'userId': user_id,
                'message': f'{user_id} left the group'
            },
            exclude_user=user_id
        )
        
        return {
            'type': 'leave',
            'success': True,
            'message': f'Left group "{group_id}" successfully'
        }
    
    async def handle_members(self, data: dict, user_id: str) -> Dict[str, Any]:
        group_id = data.get('groupId', '').strip()
        
        group = self.data.get_group(group_id)
        if not group:
            return {
                'type': 'members',
                'success': False,
                'message': f'Group "{group_id}" does not exist'
            }
        
        if not group.is_member(user_id):
            return {
                'type': 'members',
                'success': False,
                'message': 'You can only view members of groups you belong to'
            }
        
        return {
            'type': 'members',
            'success': True,
            'groupId': group_id,
            'members': list(group.members),
            'message': f'{len(group.members)} member(s) in group'
        }
    
    async def handle_chat_message(self, data: dict, user_id: str, websocket) -> Dict[str, Any]:
        group_id = data.get('groupId', '').strip()
        message_text = data.get('message', '').strip()
        recipient_id = data.get('recipientId')
        
        # encrypted_msg = encrypt(message_text)  
        
        if not message_text:
            return {
                'type': 'message',
                'success': False,
                'message': 'Message cannot be empty'
            }
        
        group = self.data.get_group(group_id)
        if not group:
            return {
                'type': 'message',
                'success': False,
                'message': f'Group "{group_id}" does not exist'
            }
        
        if not group.is_member(user_id):
            return {
                'type': 'message',
                'success': False,
                'message': f'You are not a member of "{group_id}"'
            }
        
        if recipient_id:
            if not group.is_member(recipient_id):
                return {
                    'type': 'message',
                    'success': False,
                    'message': f'User "{recipient_id}" is not a member of this group'
                }
        
        msg = Message(
            message_id=self.data.get_next_message_id(),
            group_id=group_id,
            sender_id=user_id,
            message=message_text,
            timestamp=time.time(),
            recipient_id=recipient_id
        )
        
        group.add_message(msg)
        preview = (message_text[:48] + '..') if len(message_text) > 50 else message_text
        logger.info(f"[{user_id}] Message in {group_id}: {preview}")
        
        message_data = {
            'type': 'newMessage',
            'groupId': group_id,
            'messageData': msg.to_dict()
        }
        
        if recipient_id:
            await self.send_to_user(recipient_id, message_data)
        else:
            await self.broadcast_to_group(group_id, message_data, exclude_user=user_id)
        
        return {
            'type': 'message',
            'success': True,
            'message': 'Message sent',
            'messageData': msg.to_dict()
        }
    
    async def handle_previous(self, data: dict, user_id: str) -> Dict[str, Any]:
        group_id = data.get('groupId', '').strip()
        
        group = self.data.get_group(group_id)
        if not group:
            return {
                'type': 'previous',
                'success': False,
                'message': f'Group "{group_id}" does not exist'
            }
        
        if not group.is_member(user_id):
            return {
                'type': 'previous',
                'success': False,
                'message': 'You must be a member to view previous messages'
            }
        
        if group.has_requested_previous(user_id):
            return {
                'type': 'previous',
                'success': False,
                'message': 'You have already requested previous messages once',
                'messages': []
            }
        
        group.mark_previous_requested(user_id)
        
        messages = group.get_messages_for_user(user_id)
        
        logger.info(f"[{user_id}] Requested previous messages from {group_id}: {len(messages)} messages")
        
        return {
            'type': 'previous',
            'success': True,
            'groupId': group_id,
            'messages': [msg.to_dict() for msg in messages],
            'message': f'Retrieved {len(messages)} previous message(s)'
        }
    
    async def broadcast_to_group(self, group_id: str, message: dict, exclude_user: str = None):
        group = self.data.get_group(group_id)
        if not group:
            logger.warning(f"Attempted to broadcast to non-existent group: {group_id}")
            return
        
        # tasks = []
        # for member in group.members:
        #     if member != exclude_user:
        #         tasks.append(self.send_to_user(member, message))
        # await asyncio.gather(*tasks)
        
        logger.info(f"Broadcasting to group {group_id} (members: {group.members}), excluding {exclude_user}")
        
        for member_id in group.members:
            if member_id == exclude_user:
                continue
            
            logger.info(f"Sending to member: {member_id}")
            await self.send_to_user(member_id, message)
    
    async def send_to_user(self, user_id: str, message: dict):
        websocket = self.data.get_user_connection(user_id)
        if websocket:
            try:
                # print(f"Sending message to {user_id}")  # kept for debugging
                await websocket.send(json.dumps(message))
            except Exception as e:
                logger.error(f"Error sending to {user_id}: {e}")
    
    async def handle_my_groups(self, data: dict, user_id: str) -> Dict[str, Any]:
        user_groups = self.data.get_user_groups(user_id)
        
        return {
            'type': 'myGroups',
            'groups': [group.to_dict() for group in user_groups]
        }
    
    async def handle_approve(self, data: dict, user_id: str, websocket) -> Dict[str, Any]:
        group_id = data.get('groupId', '').strip()
        request_user_id = data.get('userId', '').strip()
        
        group = self.data.get_group(group_id)
        if not group:
            return {
                'type': 'approve',
                'success': False,
                'message': f'Group "{group_id}" not found'
            }
        
        if not group.is_admin(user_id):
            return {
                'type': 'approve',
                'success': False,
                'message': 'Only the admin can approve join requests'
            }
        
        if not group.approve_request(request_user_id):
            return {
                'type': 'approve',
                'success': False,
                'message': f'No pending request from {request_user_id}'
            }
        
        logger.info(f"[{user_id}] Approved {request_user_id} to join {group_id}")
        
        await self.send_to_user(
            request_user_id,
            {
                'type': 'joinApproved',
                'groupId': group_id,
                'message': f'Your request to join "{group_id}" was approved!',
                'group': group.to_dict()
            }
        )
        
        await self.broadcast_to_group(
            group_id,
            {
                'type': 'memberJoined',
                'groupId': group_id,
                'userId': request_user_id,
                'message': f'{request_user_id} joined the group'
            },
            exclude_user=request_user_id
        )
        
        return {
            'type': 'approve',
            'success': True,
            'message': f'Approved {request_user_id} to join "{group_id}"',
            'pendingRequests': group.get_pending_requests()
        }
    
    async def handle_reject(self, data: dict, user_id: str, websocket) -> Dict[str, Any]:
        group_id = data.get('groupId', '').strip()
        request_user_id = data.get('userId', '').strip()
        
        group = self.data.get_group(group_id)
        if not group:
            return {
                'type': 'reject',
                'success': False,
                'message': f'Group "{group_id}" not found'
            }
        
        if not group.is_admin(user_id):
            return {
                'type': 'reject',
                'success': False,
                'message': 'Only the admin can reject join requests'
            }
        
        if not group.reject_request(request_user_id):
            return {
                'type': 'reject',
                'success': False,
                'message': f'No pending request from {request_user_id}'
            }
        
        logger.info(f"[{user_id}] Rejected {request_user_id} from joining {group_id}")
        
        await self.send_to_user(
            request_user_id,
            {
                'type': 'joinRejected',
                'groupId': group_id,
                'message': f'Your request to join "{group_id}" was rejected'
            }
        )
        
        return {
            'type': 'reject',
            'success': True,
            'message': f'Rejected {request_user_id} from joining "{group_id}"',
            'pendingRequests': group.get_pending_requests()
        }
    
    async def handle_get_requests(self, data: dict, user_id: str) -> Dict[str, Any]:
        group_id = data.get('groupId', '').strip()
        
        group = self.data.get_group(group_id)
        if not group:
            return {
                'type': 'requests',
                'success': False,
                'message': f'Group "{group_id}" not found'
            }
        
        if not group.is_admin(user_id):
            return {
                'type': 'requests',
                'success': False,
                'message': 'Only the admin can view join requests'
            }
        
        return {
            'type': 'requests',
            'success': True,
            'groupId': group_id,
            'requests': group.get_pending_requests()
        }
    
    async def broadcast_to_all(self, message: dict):
        for user_id, websocket in self.data.user_connections.items():
            try:
                await websocket.send(json.dumps(message))
            except Exception as e:
                logger.error(f"Error broadcasting to {user_id}: {e}")
