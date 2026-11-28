"""Validate explicit physical-road references; never infer disruptions from scores."""
from copy import deepcopy
from backend.app.routing.baseline import resolve_node
from backend.app.simulation.network_model import copy_network,physical_mapping,validate_network


class InvalidScenario(ValueError):
    pass


def validate_assumptions(baseline,mapping,request):
    validate_network(baseline)
    if physical_mapping(baseline)!=mapping:
        raise InvalidScenario('Physical mapping does not match the baseline graph')
    for change in request.hypothetical_disruptions:
        segment=mapping.get(change.physical_segment_id)
        if segment is None:
            raise InvalidScenario('Unknown physical-segment reference: '+change.physical_segment_id)
        if segment['ambiguous']:
            raise InvalidScenario('An ambiguous physical-segment mapping cannot be disrupted')
    if request.route:
        try:
            resolve_node(baseline,request.route.origin); resolve_node(baseline,request.route.destination)
        except ValueError:
            raise InvalidScenario('Origin and destination must be valid existing baseline node IDs') from None


def apply_hypothetical_changes(baseline,mapping,request):
    validate_assumptions(baseline,mapping,request)
    scenario=copy_network(baseline)
    lookup={(str(u),str(v),str(k)):(u,v,k) for u,v,k in baseline.edges(keys=True)}
    changes=[]
    for change in request.hypothetical_disruptions:
        references=mapping[change.physical_segment_id]['edges']
        first=references[0]
        length=baseline.edges[lookup[(first['u'],first['v'],first['key'])]]['metric_length_m']
        for edge in references:
            identity=lookup[(edge['u'],edge['v'],edge['key'])]
            if baseline.edges[identity]['edge_id']!=edge['edge_id']:
                raise InvalidScenario('A physical segment references the wrong keyed edge')
            scenario.remove_edge(*identity)
        changes.append({'physical_segment_id':change.physical_segment_id,'hypothetical':True,
            'reason':change.reason,'removed_directed_edges':deepcopy(references),'physical_length_m':length,
            'interpretation':'user_supplied_exercise_assumption'})
    validate_network(scenario)
    return scenario,changes
