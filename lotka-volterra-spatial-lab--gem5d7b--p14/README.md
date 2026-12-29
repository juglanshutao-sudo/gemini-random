# Predator–Prey Phase Space & Hopf Bifurcation Lab (`lotka-volterra-spatial-lab--gem5d7b--p14`)

- **Batch**: `20261230-gem-5d7b` | **Slot**: `P14` | **Category**: `F`
- **Entrypoint**: `index.html` | **Stage**: `V3 (已完成)` | **Independent Reviews**: `1`

## Summary
Interactive RK4 predator–prey phase portrait comparing classic Lotka–Volterra Hamiltonian conservation with Rosenzweig–MacArthur paradox-of-enrichment Hopf limit cycles, backed by verify_lv.py.

## Independent Review & V3 Iteration
Reviewer C independently verified analytic Jacobian trace=0 at exact K_crit=3.647059 and LV max Hamiltonian drift 8.50e-9 (PASS); noted minor 0D ODE scope and fixed T=60 horizon.

## References
- [Rosenzweig (1971) Paradox of Enrichment: Destabilization of Exploitation Ecosystems, Science](https://www.science.org/doi/10.1126/science.171.3969.385)
- [Strogatz (2015) Nonlinear Dynamics and Chaos](https://www.stevenstrogatz.com/books/nonlinear-dynamics-and-chaos-with-applications-to-physics-biology-chemistry-and-engineering)
- [Lotka (1925) Elements of Physical Biology / Volterra (1926)](https://en.wikipedia.org/wiki/Lotka%E2%80%93Volterra_equations)
