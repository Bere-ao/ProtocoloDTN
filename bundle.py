
import time
from typing import List, Dict, Any
from enum import Enum

class BundleStatus(Enum):
    CREATED = "Creado"
    IN_TRANSIT = "En Tránsito"
    DELIVERED = "Entregado"
    EXPIRED = "Expirado"

class Bundle:
    def __init__(self, bundle_id: str, source: str, destination: str, size: int, ttl: int = 1000):
        self.id = bundle_id
        self.source = source
        self.destination = destination
        self.size = size
        self.ttl = ttl
        self.creation_time = time.time()
        self.hops: List[str] = [source]
        self.delivery_time = None
        self.current_location = source
        self.status = BundleStatus.CREATED
        self.transit_history: List[Dict[str, Any]] = []
        
        self.transit_history.append({
            'time': self.creation_time,
            'location': source,
            'event': 'created'
        })
    
    def is_expired(self) -> bool:
        return (time.time() - self.creation_time) > self.ttl
    
    def add_hop(self, node: str, from_node: str = None):
        self.hops.append(node)
        self.current_location = node
        self.status = BundleStatus.IN_TRANSIT
        
        self.transit_history.append({
            'time': time.time(),
            'location': node,
            'from_location': from_node,
            'event': 'transit'
        })
    
    def mark_delivered(self):
        self.delivery_time = time.time()
        self.current_location = self.destination
        self.status = BundleStatus.DELIVERED
        
        self.transit_history.append({
            'time': self.delivery_time,
            'location': self.destination,
            'event': 'delivered'
        })
    
    def get_current_path(self):
        """Retorna la ruta actual del bundle"""
        return self.hops
    
    def get_num_hops(self) -> int:
        """Retorna el número de saltos (excluyendo el nodo origen)"""
        return len(self.hops) - 1
    
    def get_delivery_time(self) -> float:
        """Retorna el tiempo de entrega en segundos, o None si no fue entregado"""
        if self.delivery_time:
            return self.delivery_time - self.creation_time
        return None
    
    def get_delivery_flag(self) -> int:
        """Retorna 1 si fue entregado, 0 si no"""
        return 1 if self.delivery_time else 0
    
    def __str__(self):
        status = "ENTREGADO" if self.delivery_time else f"EN TRÁNSITO ({self.current_location})"
        return f"Bundle {self.id}: {self.source} → {self.destination} [{status}]"