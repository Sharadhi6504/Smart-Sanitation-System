import importlib
pkgs=['pandas','sklearn','joblib','pyarrow','numpy']
for p in pkgs:
    try:
        importlib.import_module(p)
        print(p+': OK')
    except Exception as e:
        print(p+': MISSING - '+str(e))
