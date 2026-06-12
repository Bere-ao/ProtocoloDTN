import random
import time
import math
from typing import Dict, List, Set, Tuple
from bundle import Bundle, BundleStatus

class DTNProphet:
    def __init__(self, network, delivery_predictability_init: float = 0.75, 
                 gamma: float = 0.98, beta: float = 0.25, p_encounter_max: float = 0.9,
                 failure_scenario: str = "stable"):
        self.network = network
        self.delivery_predictability_init = delivery_predictability_init
        self.gamma = gamma
        self.beta = beta
        self.p_encounter_max = p_encounter_max
        self.failure_scenario = failure_scenario
        
        # Inicializar matriz de predictibilidad de entrega
        self.delivery_predictability: Dict[str, Dict[str, float]] = {}
        for node in network.graph.nodes():
            self.delivery_predictability[node] = {}
            for other_node in network.graph.nodes():
                if node == other_node:
                    self.delivery_predictability[node][other_node] = 1.0
                else:
                    self.delivery_predictability[node][other_node] = delivery_predictability_init
        
        self.bundles: Dict[str, Bundle] = {}
        self.node_buffers: Dict[str, List[str]] = {node: [] for node in network.graph.nodes()}
        self.encounter_history: Dict[str, Dict[str, float]] = {}
        
        self.metrics = {
            'bundles_created': 0,
            'bundles_delivered': 0,
            'bundles_expired': 0,
            'transmission_failures': 0,
            'total_delay': 0,
            'total_hops': 0,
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
        
        self.transmission_log.append({
            'time': time.time(),
            'type': 'bundle_created',
            'bundle_id': bundle_id,
            'source': source,
            'destination': destination,
            'message': f'📦 Bundle {bundle_id} creado en {source} con destino {destination} (PROPHET)'
        })
        
        return bundle_id
    
    def _simulate_transmission_failure(self, sender: str, receiver: str, transmission_delay: float) -> bool:
        """Simula fallos durante transmisión para PROPHET"""
        # PROPHET tiene menos fallos debido a decisiones inteligentes
        failure_probabilities = {
            "stable": 0.03,      # 3% fallos en escenario estable
            "intermittent": 0.20, # 20% fallos en escenario intermitente
        }
        
        base_failure_prob = failure_probabilities.get(self.failure_scenario, 0.15)
        
        # Usar predictibilidad para ajustar probabilidad de fallo
        avg_predictability = (self.delivery_predictability[sender][receiver] + 
                             self.delivery_predictability[receiver][sender]) / 2
        
        availability = self.network.graph[sender][receiver]['availability']
        
        # Ajustar por predictibilidad (mejor predictibilidad = menos fallos)
        predictability_factor = 1 - (avg_predictability * 0.7)
        adjusted_failure_prob = base_failure_prob * (1 - availability) * predictability_factor
        
        duration_factor = min(transmission_delay / 15.0, 1.0)
        final_failure_prob = adjusted_failure_prob * (1 + duration_factor * 0.3)
        
        return random.random() < final_failure_prob
    
    def update_predictability(self, node_a: str, node_b: str):
        """Actualiza la predictibilidad de entrega cuando dos nodos se encuentran"""
        # Actualización por encuentro directo
        current_p = self.delivery_predictability[node_a][node_b]
        new_p = current_p + (1 - current_p) * self.delivery_predictability_init
        self.delivery_predictability[node_a][node_b] = min(new_p, self.p_encounter_max)
        
        # Actualización transitiva
        for node_k in self.network.graph.nodes():
            if node_k != node_a and node_k != node_b:
                p_ak = self.delivery_predictability[node_a][node_k]
                p_ab = self.delivery_predictability[node_a][node_b]
                p_bk = self.delivery_predictability[node_b][node_k]
                
                transitive_update = p_ak + (1 - p_ak) * p_ab * p_bk * self.beta
                self.delivery_predictability[node_a][node_k] = transitive_update
    
    def age_predictabilities(self):
        """Envejece las predictibilidades con el tiempo"""
        for node_a in self.network.graph.nodes():
            for node_b in self.network.graph.nodes():
                if node_a != node_b:
                    self.delivery_predictability[node_a][node_b] *= self.gamma
    
    def should_forward(self, current_node: str, candidate_node: str, destination: str) -> bool:
        """Decide si forwardear un bundle basado en predictibilidades PROPHET"""
        p_current = self.delivery_predictability[current_node][destination]
        p_candidate = self.delivery_predictability[candidate_node][destination]
        
        # Forwardear solo si el candidato tiene mejor predictibilidad
        return p_candidate > p_current
    
    def simulate_contact_opportunity(self, node1: str, node2: str) -> bool:
        """Simula una ventana de contacto entre dos nodos usando PROPHET"""
        if not self.network.graph.has_edge(node1, node2):
            return False
        
        availability = self.network.graph[node1][node2]['availability']
        if random.random() > availability:
            self.transmission_log.append({
                'time': time.time(),
                'type': 'link_unavailable',
                'nodes': (node1, node2),
                'message': f'🔴 Enlace {node1}-{node2} no disponible (PROPHET)'
            })
            return False
        
        # Actualizar predictibilidades PROPHET
        self.update_predictability(node1, node2)
        self.update_predictability(node2, node1)
        
        self.transmission_log.append({
            'time': time.time(),
            'type': 'contact_opportunity',
            'nodes': (node1, node2),
            'message': f'🟢 Contacto PROPHET: {node1} <-> {node2} - Predictibilidad actualizada'
        })
        
        # Intercambiar bundles en ambas direcciones usando estrategia PROPHET
        bundles_transferred = self._exchange_bundles_prophet(node1, node2)
        bundles_transferred += self._exchange_bundles_prophet(node2, node1)
        
        # Envejecer predictibilidades después del contacto
        self.age_predictabilities()
        
        return bundles_transferred > 0
    
    def _exchange_bundles_prophet(self, sender: str, receiver: str) -> int:
        """Intercambia bundles usando la estrategia PROPHET"""
        bundles_transferred = 0
        bundles_to_remove = []
        
        for bundle_id in list(self.node_buffers[sender]):
            if bundle_id not in self.bundles:
                bundles_to_remove.append(bundle_id)
                continue
                
            bundle = self.bundles[bundle_id]
            destination = bundle.destination
            
            # Usar PROPHET para decidir si forwardear
            if self.should_forward(sender, receiver, destination):
                if bundle_id not in self.node_buffers[receiver]:
                    transmission_delay = self.network.graph[sender][receiver]['delay']
                    
                    # Simular posible fallo durante transmisión
                    if self._simulate_transmission_failure(sender, receiver, transmission_delay):
                        self.metrics['transmission_failures'] += 1
                        self.transmission_log.append({
                            'time': time.time(),
                            'type': 'transmission_failed',
                            'bundle_id': bundle_id,
                            'from_node': sender,
                            'to_node': receiver,
                            'predictability_sender': self.delivery_predictability[sender][destination],
                            'predictability_receiver': self.delivery_predictability[receiver][destination],
                            'message': f'❌ Transmisión PROPHET fallida: {sender} → {receiver} '
                                      f'(Bundle {bundle_id})'
                        })
                        continue
                    
                    time.sleep(transmission_delay * 0.1)
                    
                    self.node_buffers[receiver].append(bundle_id)
                    bundle.add_hop(receiver, sender)
                    bundles_transferred += 1
                    
                    p_sender = self.delivery_predictability[sender][destination]
                    p_receiver = self.delivery_predictability[receiver][destination]
                    
                    self.transmission_log.append({
                        'time': time.time(),
                        'type': 'bundle_transferred',
                        'bundle_id': bundle_id,
                        'from_node': sender,
                        'to_node': receiver,
                        'delay': transmission_delay,
                        'predictability_sender': p_sender,
                        'predictability_receiver': p_receiver,
                        'message': f'📤 PROPHET {sender} → {receiver}: Bundle {bundle_id} '
                                  f'(P_{sender}={p_sender:.3f}, P_{receiver}={p_receiver:.3f})'
                    })
                    
                    if receiver == destination:
                        self._deliver_bundle(bundle_id)
        
        for bundle_id in bundles_to_remove:
            if bundle_id in self.node_buffers[sender]:
                self.node_buffers[sender].remove(bundle_id)
        
        return bundles_transferred
    
    def _deliver_bundle(self, bundle_id: str):
        """Marca un bundle como entregado"""
        bundle = self.bundles[bundle_id]
        bundle.mark_delivered()
        
        self.metrics['bundles_delivered'] += 1
        delivery_delay = bundle.delivery_time - bundle.creation_time
        self.metrics['total_delay'] += delivery_delay
        self.metrics['total_hops'] += len(bundle.hops)
        
        self.transmission_log.append({
            'time': time.time(),
            'type': 'bundle_delivered',
            'bundle_id': bundle_id,
            'destination': bundle.destination,
            'delay': delivery_delay,
            'hops': len(bundle.hops),
            'message': f'🎯 BUNDLE PROPHET ENTREGADO: {bundle_id} en {bundle.destination} '
                      f'(Tiempo: {delivery_delay:.2f}s, Saltos: {len(bundle.hops)})'
        })
        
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
        """Retorna las transmisiones activas actuales"""
        current_transmissions = []
        for log_entry in reversed(self.transmission_log):
            if log_entry['type'] == 'bundle_transferred':
                if time.time() - log_entry['time'] < 5:
                    current_transmissions.append((
                        log_entry['from_node'],
                        log_entry['to_node'],
                        log_entry['bundle_id']
                    ))
        return current_transmissions
    
    def get_predictability_matrix(self) -> Dict[str, Dict[str, float]]:
        """Retorna la matriz de predictibilidades actual"""
        return self.delivery_predictability
    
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
        """Retorna la actividad reciente"""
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
                    'message': f'💀 Bundle PROPHET expirado: {bundle_id} en {bundle.current_location}'
                })
        
        for bundle_id in expired_bundles:
            if bundle_id in self.bundles:
                del self.bundles[bundle_id]
            for node_buffer in self.node_buffers.values():
                if bundle_id in node_buffer:
                    node_buffer.remove(bundle_id)
    
    def get_metrics(self) -> Dict:
        """Calcula métricas de desempeño incluyendo fallos"""
        total_created = self.metrics['bundles_created']
        total_delivered = self.metrics['bundles_delivered']
        total_failed = self.metrics['transmission_failures']
        
        delivery_rate = (total_delivered / max(1, total_created)) * 100
        failure_rate = (total_failed / max(1, total_created)) * 100
        
        avg_delay = (self.metrics['total_delay'] / 
                    max(1, total_delivered)) if total_delivered > 0 else 0
        
        avg_hops = (self.metrics['total_hops'] / 
                   max(1, total_delivered)) if total_delivered > 0 else 0
        
        simulation_time = time.time() - self.metrics['start_time']
        
        return {
            'delivery_rate': delivery_rate,
            'failure_rate': failure_rate,
            'average_delay': avg_delay,
            'average_hops': avg_hops,
            'bundles_created': total_created,
            'bundles_delivered': total_delivered,
            'bundles_expired': self.metrics['bundles_expired'],
            'transmission_failures': total_failed,
            'simulation_time': simulation_time,
            'active_bundles': len([b for b in self.bundles.values() if b.delivery_time is None and not b.is_expired()])
        }
    
    def print_predictability_matrix(self):
        """Imprime la matriz de predictibilidades actual"""
        print("\n=== MATRIZ DE PREDICTIBILIDAD PROPHET ===")
        nodes = list(self.network.graph.nodes())
        print("    " + " ".join(f"{node:>8}" for node in nodes))
        for node_a in nodes:
            print(f"{node_a:8}", end="")
            for node_b in nodes:
                print(f"{self.delivery_predictability[node_a][node_b]:8.3f}", end="")
            print()
    
    def print_current_status(self):
        """Imprime el estado actual de la simulación"""
        print("\n=== ESTADO ACTUAL PROPHET ===")
        print(f"Bundles creados: {self.metrics['bundles_created']}")
        print(f"Bundles entregados: {self.metrics['bundles_delivered']}")
        print(f"Bundles expirados: {self.metrics['bundles_expired']}")
        print(f"Fallos de transmisión: {self.metrics['transmission_failures']}")
        
        print("\nBuffers por nodo:")
        for node, buffer_list in self.node_buffers.items():
            print(f"  {node}: {len(buffer_list)} bundles")
        
        metrics = self.get_metrics()
        print(f"Tasa de entrega: {metrics['delivery_rate']:.2f}%")
        print(f"Tasa de fallos: {metrics['failure_rate']:.2f}%")
        print(f"Latencia promedio: {metrics['average_delay']:.2f}s")
        print(f"Saltos promedio: {metrics['average_hops']:.2f}")