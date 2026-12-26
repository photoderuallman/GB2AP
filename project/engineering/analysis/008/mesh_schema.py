"""Dependency-free task 008 qualification report schema."""
NAMES = ("positive_volumes","orthogonality","cv_subvolume_ratio","cv_face_area_ratio","skewness","dt_ratio",
         "wall_y_plus","prism_layers","prism_growth","prism_to_tet","collapsed_prisms","section_points",
         "leading_spacing","shock_spacing","trailing_edge","span_stations","tip_caps","control_gaps",
         "half_symmetry","full_symmetry","neighbor_growth","wake_size","farfield","residual_drop",
         "force_stability","force_symmetry","mesh_independence")


def result(value, passed, units, definition, **more):
    return dict(status="UNVERIFIED" if passed is None else ("PASS" if passed else "FAIL"),
                value=value, units=units, definition=definition, **more)

