import passiogo
s = passiogo.getSystemFromID(2343)
vs = s.getVehicles()
for v in vs[:4]:
    print(f"Vehicle: {v.name}")
    print(f"  routeName: {v.routeName}")
    print(f"  longitude: {v.longitude}")
    print(f"  more: {v.more}")
    print(f"  type: {v.type}")
    print(f"  all attrs: { {k: getattr(v, k, None) for k in ['id','name','routeId','routeName','longitude','speed','color','paxLoad','calculatedCourse','outOfService','more']} }")
    print()
