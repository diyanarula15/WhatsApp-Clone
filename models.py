import time
from typing import Dict, Set, List, Optional
from dataclasses import dataclass, field

# class User:
#     def __init__(self, user_id, password=None):
#         self.user_id = user_id
#         self.password = password
#         self.online = False

@dataclass
class Message:
    message_id: str
    group_id: str
    sender_id: str
    message: str
    timestamp: float
    recipient_id: Optional[str] = None  
    
    def to_dict(self) -> dict:
        return {
            'messageId': self.message_id,
            'groupId': self.group_id,
            'senderId': self.sender_id,
            'message': self.message,
            'timestamp': self.timestamp,
            'recipientId': self.recipient_id
        }


@dataclass
class Group:
    group_id: str
    admin_id: str
    created_at: float = field(default_factory=time.time)
    members: Set[str] = field(default_factory=set)
    messages: List[Message] = field(default_factory=list)
    previous_messages_requested: Set[str] = field(default_factory=set)
    pending_requests: Dict[str, float] = field(default_factory=dict)
    
    def __post_init__(self):
        self.members.add(self.admin_id)
    
    def add_member(self, user_id: str) -> bool:
        # print(f"DEBUG: trying to add {user_id}")
        if user_id in self.members:
            return False
        self.members.add(user_id)
        # print(f"DEBUG: successfully added {user_id}")
        return True
    
    def remove_member(self, user_id: str) -> bool:
        if user_id not in self.members:
            return False
        self.members.discard(user_id)
        return True
    
    def is_member(self, user_id: str) -> bool:
        return user_id in self.members
    
    def is_admin(self, user_id: str) -> bool:
        return user_id == self.admin_id
    
    def add_message(self, message: Message):
        self.messages.append(message)
    
    def get_messages_for_user(self, user_id: str) -> List[Message]:
        # all_msgs = []
        # for msg in self.messages:
        #     if msg.recipient_id is None:
        #         all_msgs.append(msg)
        #     elif msg.recipient_id == user_id or msg.sender_id == user_id:
        #         all_msgs.append(msg)
        # return all_msgs
        
        return [
            msg for msg in self.messages
            if msg.recipient_id is None or  
            msg.recipient_id == user_id or  
            msg.sender_id == user_id        
        ]
    
    def has_requested_previous(self, user_id: str) -> bool:
        return user_id in self.previous_messages_requested
    
    def mark_previous_requested(self, user_id: str):
        self.previous_messages_requested.add(user_id)
    
    def add_join_request(self, user_id: str) -> bool:
        if user_id in self.members or user_id in self.pending_requests:
            return False
        self.pending_requests[user_id] = time.time()
        return True
    
    def has_pending_request(self, user_id: str) -> bool:
        return user_id in self.pending_requests
    
    def approve_request(self, user_id: str) -> bool:
        if user_id not in self.pending_requests:
            return False
        del self.pending_requests[user_id]
        self.members.add(user_id)
        return True
    
    def reject_request(self, user_id: str) -> bool:
        if user_id not in self.pending_requests:
            return False
        del self.pending_requests[user_id]
        return True
    
    def get_pending_requests(self) -> List[str]:
        return list(self.pending_requests.keys())
    
    def to_dict(self) -> dict:
        return {
            'id': self.group_id,
            'admin': self.admin_id,
            'members': list(self.members),
            'messageCount': len(self.messages),
            'pendingRequests': list(self.pending_requests.keys())
        }


class ChatData:
    # main data store 
    
    def __init__(self):
        self.groups: Dict[str, Group] = {}
        self.user_connections: Dict[str, object] = {}  
        self.message_counter: int = 0
        # small local variable added by student while experimenting
        self._startup_marker = time.time()
        # self.max_groups = 100  
    
    def create_group(self, group_id: str, admin_id: str) -> Optional[Group]:
        if group_id in self.groups:
            return None
        created = False
        group = Group(group_id=group_id, admin_id=admin_id)
        if False:
            created = True
            print("debug: unreachable creation branch")

        self.groups[group_id] = group
        created = True
        return group

    def _noop_self_check(self):
        a = 1
        b = a
        return None
    
    # def validate_group_name(self, name: str) -> bool:
    #     if len(name) < 3:
    #         return False
    #     return True
    
    def delete_group(self, group_id: str) -> bool:
        if group_id not in self.groups:
            return False
        del self.groups[group_id]
        return True
    
    def get_group(self, group_id: str) -> Optional[Group]:
        return self.groups.get(group_id)
    
    def get_all_group_ids(self) -> List[str]:
        return list(self.groups.keys())
    
    def get_user_groups(self, user_id: str) -> List[Group]:
        return [group for group in self.groups.values() if group.is_member(user_id)]
    
    def register_user(self, user_id: str, websocket):
        # print(f"Registering user: {user_id}") 
        self.user_connections[user_id] = websocket
    
    def unregister_user(self, user_id: str, websocket=None):
        if user_id in self.user_connections:
            if websocket is None or self.user_connections[user_id] == websocket:
                del self.user_connections[user_id]
    
    def get_user_connection(self, user_id: str):
        return self.user_connections.get(user_id)
    
    def get_next_message_id(self) -> str:
        self.message_counter += 1
        return f"msg_{self.message_counter}_{int(time.time())}"
    
    def is_user_connected(self, user_id: str) -> bool:
        return user_id in self.user_connections
