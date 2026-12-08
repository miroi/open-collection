Slab+Hg energy: -1399.9108 eV
------------------------------------------------------------
  cycle        total energy    energy error   density error
------------------------------------------------------------
      1    -0.8480358009790  -8.4803580E-01   4.0283892E-08
      2    -0.8480358009790   1.1102230E-16   3.6255503E-08
------------------------------------------------------------

 total:                                   0.036 sec
Isolated Hg energy: -23.0762 eV

Hg adsorption energy on Au(111) fcc hollow: -0.7715 eV

Conclusion: tblite cannot reliably complete this calculation
Your log clearly shows that certain optimization steps (such as around step 150) experience energy spikes reaching +400 eV, followed by complete failure to converge. Academic literature has confirmed that the default Broyden mixer used by the xTB program fails to converge for the Au₃₆ cluster, exhibiting strong oscillations, whereas the GDM (Grassmann manifold minimization) algorithm can converge smoothly. However, the tblite ASE interface you are using does not expose the GDM mixer option; its mixer parameter only controls the number of historical vectors for Broyden, not the algorithm type. In other words, you cannot solve this problem through ASE parameters.
