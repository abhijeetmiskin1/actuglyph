# ActuGlyph Known Limitations & Scientific Boundaries

1. **Restricted 2D / 2.5D Rigid-Body Physics**: The initial release models planar rigid bodies (rectangles, circles, convex polygons, radial capsules) with optional z-layer intervals under fixed-axis translation, bounded single-pivot rotation, and finite-state removal transitions. It does not model 3D free-space motion planning, gravity, friction, deformation, torque, or real CAD tolerances.
2. **Not Certified for Real Maintenance**: Synthetic mechanical scenes are evaluation instruments for multimodal AI models and must never be used to authorize real-world equipment repair or safety decisions.
3. **Solver Independence Reduces, Does Not Eliminate, Risk**: Independent geometric algorithms and certificate checking reduce shared-bug risk, but blind human review remains necessary for perceptual answerability.
4. **Behavioral Diagnostics Are Not Internal Interpretability**: FaultTrace measures behavioral sensitivity to controlled evidence interventions; it does not claim access to hidden neural reasoning.
5. **Bounded Reduction Minimality**: CounterForge returns the smallest verified counterexample found within a bounded delta-debugging request budget, not a globally minimal proof.
6. **Provider Access Dependency**: Real-model evaluation (Gate G7) requires authorized vision API credentials. Offline mock tests are strictly isolated (`is_mock=True`) and never reported as benchmark research results.
