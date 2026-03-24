"""
Punto de entrada para ejecutar Subject Overview como módulo:
    python -m braviz.applications.subject_overview [scenario_id] [broadcast_addr] [receive_addr]
"""
import sys
from braviz.utilities import configure_logger_from_conf
from braviz.applications.subject_overview.app import run

configure_logger_from_conf("subject_overview")

scenario = None
server_broadcast = None
server_receive = None
subject = None

if len(sys.argv) >= 2:
    try:
        maybe_scene = int(sys.argv[1])
        if maybe_scene > 0:
            scenario = maybe_scene
    except ValueError:
        pass
    if len(sys.argv) >= 3:
        server_broadcast = sys.argv[2]
    if len(sys.argv) >= 4:
        server_receive = sys.argv[3]
    if len(sys.argv) >= 5:
        subject = sys.argv[4]

run(server_broadcast, server_receive, scenario, subject)
