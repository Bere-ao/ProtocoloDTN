import random
import time
from typing import Dict, List, Set, Tuple
from bundle import Bundle, BundleStatus

class DTNEpidemic:
    def __init__(self, network, copy_limit: int = 10, failure_scenario: str = "stable"): # <-- MODIFICADO
        self.network = network
        self.copy_limit = copy_limit
        self.failure_scenario = failure_scenario # <-- AÑADIDO
        self.bundles: Dict[str, Bundle] = {}
        self.node_buffers: Dict[str, List[str]] = {node: [] for node in network.graph.nodes()}
        self.metrics = {
            'bundles_created': 0,
            'bundles_delivered': 0,
            'bundles_expired': 0,
            'total_delay': 0,
            'total_hops': 0,
            'transmission_failures': 0, # <-- AÑADIDO
            'start_time': time.time()
        }
        self.transmission_log: List[Dict] = []
    
    def create_bundle(self, source: str, destination: str, size: int = 1024) -> str:
        bundle_id = f"bundle_{self.metrics['bundles_created']}_{int(time.time())}"
        bundle = Bundle(bundle_id, source, destination, size)

        bundle.forced_failure = False
        
        self.bundles[bundle_id] = bundle
        self.node_buffers[source].append(bundle_id)
        self.metrics['bundles_created'] += 1
        
        # Log para animación
        self.transmission_log.append({
            'time': time.time(),
            'type': 'bundle_created',
            'bundle_id': bundle_id,
            'source': source,
            'destination': destination,
            'message': f'📦 Bundle {bundle_id} creado en {source} con destino {destination}'
        })
        
        return bundle_id
    
    def simulate_contact_opportunity(self, node1: str, node2: str) -> bool:
        """Simula una ventana de contacto entre dos nodos"""
        if not self.network.graph.has_edge(node1, node2):
            return False
        
        # Verificar disponibilidad del enlace
        availability = self.network.graph[node1][node2]['availability']
        if random.random() > availability:
            self.transmission_log.append({
                'time': time.time(),
                'type': 'link_unavailable',
                'nodes': (node1, node2),
                'message': f'🔴 Enlace {node1}-{node2} no disponible'
            })
            return False
        
        self.transmission_log.append({
            'time': time.time(),
            'type': 'contact_opportunity',
            'nodes': (node1, node2),
            'message': f'🟢 Contacto exitoso: {node1} <-> {node2}'
        })
        
        # Intercambiar bundles en ambas direcciones
        bundles_transferred = self._exchange_bundles(node1, node2)
        bundles_transferred += self._exchange_bundles(node2, node1)
        
        return bundles_transferred > 0
    
    def _exchange_bundles(self, sender: str, receiver: str) -> int:
        """Implementa el algoritmo Epidemic de intercambio de bundles"""
        bundles_transferred = 0
        bundles_to_remove = []
        
        for bundle_id in list(self.node_buffers[sender]):
            if bundle_id not in self.bundles:
                bundles_to_remove.append(bundle_id)
                continue
                
            bundle = self.bundles[bundle_id]
            
            # Verificar límite de copias
            if len(bundle.hops) >= self.copy_limit:
                self.transmission_log.append({
                    'time': time.time(),
                    'type': 'copy_limit_reached',
                    'bundle_id': bundle_id,
                    'nodes': (sender, receiver),
                    'message': f'🚫 Bundle {bundle_id} alcanzó límite de copias'
                })
                continue
            
            # Si el bundle no está en el buffer del receptor
            if bundle_id not in self.node_buffers[receiver]:
                
                failure_prob = 0.0
                if self.failure_scenario == "intermittent":
                    # Usamos una probabilidad de fallo alta en el escenario intermitente
                    failure_prob = 0.25 
                
                if random.random() < failure_prob:
                    self.metrics['transmission_failures'] += 1
                    self.transmission_log.append({
                        'time': time.time(),
                        'type': 'transmission_failed',
                        'bundle_id': bundle_id,
                        'from_node': sender,
                        'to_node': receiver,
                        'message': f'❌ Transmisión fallida: {sender} → {receiver} (Epidemic)'
                    })
                    continue # Saltar la transferencia
                
                # Simular tiempo de transmisión basado en delay del enlace
                transmission_delay = self.network.graph[sender][receiver]['delay']
                time.sleep(transmission_delay * 0.1)  # Simulación acelerada
                
                self.node_buffers[receiver].append(bundle_id)
                bundle.add_hop(receiver, sender)
                bundles_transferred += 1
                
                # Log detallado para animación
                self.transmission_log.append({
                    'time': time.time(),
                    'type': 'bundle_transferred',
                    'bundle_id': bundle_id,
                    'from_node': sender,
                    'to_node': receiver,
                    'delay': transmission_delay,
                    'message': f'📤 {sender} → {receiver}: Bundle {bundle_id} (delay: {transmission_delay}s)'
                })
                
                # Verificar si llegó al destino
                if receiver == bundle.destination:
                    self._deliver_bundle(bundle_id)
        
        # Limpiar bundles que ya no existen
        for bundle_id in bundles_to_remove:
            if bundle_id in self.node_buffers[sender]:
                self.node_buffers[sender].remove(bundle_id)
        
        return bundles_transferred
    
    def _deliver_bundle(self, bundle_id: str):
        """Marca un bundle como entregado"""
        bundle = self.bundles[bundle_id]
        bundle.mark_delivered()
        
        # Actualizar métricas
        self.metrics['bundles_delivered'] += 1
        delivery_delay = bundle.delivery_time - bundle.creation_time
        self.metrics['total_delay'] += delivery_delay
        self.metrics['total_hops'] += len(bundle.hops)
        
        # Log de entrega
        self.transmission_log.append({
            'time': time.time(),
            'type': 'bundle_delivered',
            'bundle_id': bundle_id,
            'destination': bundle.destination,
            'delay': delivery_delay,
            'hops': len(bundle.hops),
            'message': f'🎯 BUNDLE ENTREGADO: {bundle_id} en {bundle.destination} '
                      f'(Tiempo: {delivery_delay:.2f}s, Saltos: {len(bundle.hops)})'
        })
        
        # Remover bundle de todos los buffers
        for node, buffer_list in self.node_buffers.items():
            if bundle_id in buffer_list:
                buffer_list.remove(bundle_id)
    
    def get_active_bundle_paths(self) -> Dict[str, List[str]]:
        """Retorna los paths de los bundles activos para animación"""
        active_paths = {}
        for bundle_id, bundle in self.bundles.items():
            if bundle.delivery_time is None and not bundle.is_expired():
                active_paths[bundle_id] = bundle.get_current_path()
        return active_paths
    
    def get_current_transmissions(self) -> List[Tuple[str, str, str]]:
        """Retorna las transmisiones activas actuales (from, to, bundle_id)"""
        current_transmissions = []
        # Buscar en el log las transmisiones más recientes
        for log_entry in reversed(self.transmission_log):
            if log_entry['type'] == 'bundle_transferred':
                # Considerar transmisiones de los últimos 5 segundos como "activas"
                if time.time() - log_entry['time'] < 5:
                    current_transmissions.append((
                        log_entry['from_node'],
                        log_entry['to_node'],
                        log_entry['bundle_id']
                    ))
        return current_transmissions
    
    def get_bundle_status(self, bundle_id: str) -> Dict:
        """Retorna el estado detallado de un bundle específico"""
        if bundle_id in self.bundles:
            bundle = self.bundles[bundle_id]
            return {
                'id': bundle.id,
                'status': bundle.status.value,
                'current_location': bundle.current_location,
                'source': bundle.source,
                'destination': bundle.destination,
                'hops': bundle.hops,
                'delivery_time': bundle.delivery_time,
                'is_expired': bundle.is_expired(),
                'detailed_route': bundle.get_detailed_route()
            }
        return None
    
    def get_recent_activity(self, last_n: int = 10) -> List[Dict]:
        """Retorna la actividad reciente para mostrar en la GUI"""
        return self.transmission_log[-last_n:]
    
    def cleanup_expired_bundles(self):
        """Limpia bundles expirados"""
        expired_bundles = []
        for bundle_id, bundle in self.bundles.items():
            if bundle.is_expired() and bundle.delivery_time is None:
                bundle.mark_expired()
                expired_bundles.append(bundle_id)
                self.metrics['bundles_expired'] += 1
                
                self.transmission_log.append({
                    'time': time.time(),
                    'type': 'bundle_expired',
                    'bundle_id': bundle_id,
                    'location': bundle.current_location,
                    'message': f'💀 Bundle expirado: {bundle_id} en {bundle.current_location}'
                })
        
        for bundle_id in expired_bundles:
            if bundle_id in self.bundles:
                del self.bundles[bundle_id]
            for node_buffer in self.node_buffers.values():
                if bundle_id in node_buffer:
                    node_buffer.remove(bundle_id)
    
    def get_metrics(self) -> Dict:
        """Calcula métricas de desempeño incluyendo fallos (MODIFICADO)"""
        total_created = self.metrics['bundles_created']
        total_delivered = self.metrics['bundles_delivered']
        total_failed = self.metrics.get('transmission_failures', 0)
        
        delivery_rate = (total_delivered / max(1, total_created)) * 100
        failure_rate = (total_failed / max(1, total_created)) * 100 # <-- AÑADIDO
        
        avg_delay = (self.metrics['total_delay'] / 
                    max(1, total_delivered)) if total_delivered > 0 else 0
        
        avg_hops = (self.metrics['total_hops'] / 
                   max(1, total_delivered)) if total_delivered > 0 else 0
        
        simulation_time = time.time() - self.metrics['start_time']
        
        return {
            'delivery_rate': delivery_rate,
            'failure_rate': failure_rate, # <-- AÑADIDO
            'average_delay': avg_delay,
            'average_hops': avg_hops,
            'bundles_created': total_created,
            'bundles_delivered': total_delivered,
            'bundles_expired': self.metrics['bundles_expired'],
            'transmission_failures': total_failed, # <-- AÑADIDO
            'simulation_time': simulation_time,
            'active_bundles': len([b for b in self.bundles.values() if b.delivery_time is None and not b.is_expired()])
        }
    
    def print_current_status(self):
        """Imprime el estado actual de la simulación (MODIFICADO)"""
        print("\n=== ESTADO ACTUAL ===")
        print(f"Bundles creados: {self.metrics['bundles_created']}")
        print(f"Bundles entregados: {self.metrics['bundles_delivered']}")
        print(f"Bundles expirados: {self.metrics['bundles_expired']}")
        print(f"Fallos de transmisión: {self.metrics.get('transmission_failures', 0)}") # <-- AÑADIDO
        
        print("\nBuffers por nodo:")
        for node, buffer_list in self.node_buffers.items():
            print(f"  {node}: {len(buffer_list)} bundles")
        
        metrics = self.get_metrics()
        print(f"\nTasa de entrega: {metrics['delivery_rate']:.2f}%")
        print(f"Tasa de fallos: {metrics.get('failure_rate', 0):.2f}%") # <-- AÑADIDO
        print(f"Latencia promedio: {metrics['average_delay']:.2f}s")
        print(f"Saltos promedio: {metrics['average_hops']:.2f}")