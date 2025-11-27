import argparse
from pathlib import Path
import joblib
import numpy as np


def get_feature_names(preprocessor):
    # Try to use sklearn's get_feature_names_out if available
    try:
        names = preprocessor.get_feature_names_out()
        return list(names)
    except Exception:
        # Fallback: attempt to build from transformer's named transformers
        names = []
        if hasattr(preprocessor, 'transformers_'):
            for name, trans, cols in preprocessor.transformers_:
                if name == 'remainder':
                    continue
                if hasattr(trans, 'get_feature_names_out'):
                    try:
                        out = trans.get_feature_names_out(cols)
                        names.extend(list(out))
                        continue
                    except Exception:
                        pass
                # otherwise, just append raw column names
                if isinstance(cols, (list, tuple)):
                    names.extend(list(cols))
        return names


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--model', required=True)
    parser.add_argument('--top', type=int, default=20)
    args = parser.parse_args()

    mpath = Path(args.model)
    if not mpath.exists():
        raise SystemExit('Model file not found: ' + str(mpath))

    pipeline = joblib.load(mpath)
    # pipeline expected: Pipeline([('pre', preprocessor), ('clf', estimator)])
    if not hasattr(pipeline, 'named_steps'):
        raise SystemExit('Loaded object is not a Pipeline')

    pre = pipeline.named_steps.get('pre')
    clf = pipeline.named_steps.get('clf')

    feat_names = []
    if pre is not None:
        feat_names = get_feature_names(pre)

    if not feat_names:
        print('Warning: could not infer feature names; using numeric indices')
        feat_names = [f'feat_{i}' for i in range(getattr(clf, 'n_features_in_', 0))]

    print('Number of features:', len(feat_names))

    if hasattr(clf, 'feature_importances_'):
        importances = clf.feature_importances_
        idx = np.argsort(importances)[::-1]
        print('\nTop feature importances:')
        for i in idx[:args.top]:
            print(f'{feat_names[i]}: {importances[i]:.6f}')
    elif hasattr(clf, 'coef_'):
        coefs = clf.coef_
        if coefs.ndim == 1:
            vals = np.abs(coefs)
        else:
            vals = np.sum(np.abs(coefs), axis=0)
        idx = np.argsort(vals)[::-1]
        print('\nTop coefficients (abs):')
        for i in idx[:args.top]:
            print(f'{feat_names[i]}: {vals[i]:.6f}')
    else:
        print('No feature_importances_ or coef_ found on estimator')


if __name__ == '__main__':
    main()
