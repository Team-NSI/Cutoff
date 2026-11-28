"""Directed before/after partitions and reachability, without population impacts."""
import math
import networkx as nx
from backend.app.geospatial.road_preprocessing import stable_id


def connectivity_snapshot(graph,baseline,mapping,boundary_ids):
    active={d['physical_segment_id'] for *_,d in graph.edges(keys=True,data=True)}
    lengths={}
    for *_,data in baseline.edges(keys=True,data=True):
        lengths.setdefault(data['physical_segment_id'],data['metric_length_m'])
    memberships={}; groups={}
    for kind,components in [('weak',nx.weakly_connected_components(graph)),('strong',nx.strongly_connected_components(graph))]:
        memberships[kind]={}; groups[kind]=[]
        for component in sorted(components,key=lambda c:sorted(map(str,c))):
            nodes=sorted(map(str,component)); identity=stable_id(kind,nodes)
            potential=sorted(set(nodes)&boundary_ids)
            groups[kind].append({'component_id':identity,'node_ids':nodes,'node_count':len(nodes),
                'contains_potential_boundary_nodes':bool(potential),'potential_boundary_node_ids':potential,
                'external_connectivity':'unverified','limited_network_extent':True})
            for node in nodes: memberships[kind][node]=identity
    reachable={str(n):set(map(str,nx.descendants(graph,n))) for n in graph}
    total=math.fsum(lengths.values()); available=math.fsum(lengths[p] for p in sorted(active))
    node_rows=[{'node_id':str(n),'weak_component':memberships['weak'][str(n)],
        'strong_component':memberships['strong'][str(n)],'reachable_other_nodes':len(reachable[str(n)])} for n in sorted(graph,key=str)]
    pairs=sum(map(len,reachable.values()))
    snapshot={'node_count':len(graph),'directed_edge_count':graph.number_of_edges(),
        'weak_component_count':len(groups['weak']),'strong_component_count':len(groups['strong']),
        'largest_weak_component_nodes':max((g['node_count'] for g in groups['weak']),default=0),
        'largest_strong_component_nodes':max((g['node_count'] for g in groups['strong']),default=0),
        'reachable_ordered_node_pairs':pairs,'unreachable_ordered_node_pairs':len(graph)*(len(graph)-1)-pairs,
        'weak_components':groups['weak'],'strong_components':groups['strong'],'node_membership':node_rows,
        'zero_degree_node_ids_within_model':sorted(str(n) for n in nx.isolates(graph)),
        'physical_availability':{'total_physical_segments':len(mapping),'available_physical_segments':len(active),
            'unavailable_physical_segments':len(mapping)-len(active),'total_physical_length_m':total,
            'available_physical_length_m':available,'unavailable_physical_length_m':math.fsum(lengths[p] for p in sorted(set(mapping)-active))}}
    return snapshot,reachable


def compare_connectivity(before,after,before_reach,after_reach,changes):
    baseline={n['node_id']:n for n in before['node_membership']}
    scenario={n['node_id']:n for n in after['node_membership']}
    transitions=[]; directed=[]
    changed_node_ids=set()
    for node in sorted(baseline):
        old,new=baseline[node],scenario[node]
        changed=old['weak_component']!=new['weak_component'] or old['strong_component']!=new['strong_component']
        if changed: changed_node_ids.add(node)
        transitions.append({'node_id':node,'baseline_weak_component':old['weak_component'],
            'scenario_weak_component':new['weak_component'],'baseline_strong_component':old['strong_component'],
            'scenario_strong_component':new['strong_component'],'component_membership_changed':changed})
        lost=sorted(before_reach[node]-after_reach[node]); gained=sorted(after_reach[node]-before_reach[node])
        if lost or gained:
            directed.append({'node_id':node,'lost_destination_node_ids':lost,'gained_destination_node_ids':gained,
                'baseline_reachable_other_nodes':len(before_reach[node]),'scenario_reachable_other_nodes':len(after_reach[node])})
    impacted_endpoints={e[k] for c in changes for e in c['removed_directed_edges'] for k in ('u','v')}
    reach_changed={r['node_id'] for r in directed}
    affected=[]
    for kind in ('weak','strong'):
        old_sets={frozenset(c['node_ids']) for c in before[kind+'_components']}
        for component in after[kind+'_components']:
            members=set(component['node_ids'])
            reasons=[]
            if frozenset(members) not in old_sets: reasons.append('component_membership_changed')
            if members&impacted_endpoints: reasons.append('contains_hypothetical_change_endpoint')
            if members&reach_changed: reasons.append('contains_node_with_directed_reachability_change')
            if reasons: affected.append({'component_kind':kind,**component,'affected_reasons':reasons,
                'wording':'Calculated component within the modelled network; external connectivity unverified.'})
    component_comparison={'node_transitions':transitions,'nodes_with_changed_component_membership':len(changed_node_ids),
        'weak_component_count_change':after['weak_component_count']-before['weak_component_count'],
        'strong_component_count_change':after['strong_component_count']-before['strong_component_count']}
    reachability={'lost_ordered_node_pairs':sum(len(r['lost_destination_node_ids']) for r in directed),
        'gained_ordered_node_pairs':sum(len(r['gained_destination_node_ids']) for r in directed),
        'nodes_with_directed_reachability_change':len(directed),'node_changes':directed,
        'interpretation':'Modelled accessibility reduction, not a claim of real-world community isolation.'}
    return component_comparison,reachability,affected
