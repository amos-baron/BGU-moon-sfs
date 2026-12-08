# Sources

## Data (all public, NASA PDS)
| Source | What | URL |
|---|---|---|
| LROC RDR product browser | NAC DTMs, orthophotos, NAC_PHO photometric sites | https://data.lroc.im-ldi.com/lroc/rdr_product_select |
| LROC Image Search | per-image metadata (incidence, azimuth), raw EDR/CDR images | https://data.lroc.im-ldi.com/lroc/search |
| Example small DTM | NAC_DTM_ARISTARCH12.TIF (5 m/px float32, 162 MB) | https://pds.lroc.im-ldi.com/data/LRO-L-LROC-5-RDR-V1.0/LROLRC_2001/DATA/SDP/NAC_DTM/ARISTARCH12/NAC_DTM_ARISTARCH12.TIF |
| Its orthoimage (single-image input for M4) | NAC_DTM_ARISTARCH12_M1243998049_5M.IMG (uint16 I/F, scale 1.5387e-5) | https://data.lroc.im-ldi.com/lroc/view_rdr_product/NAC_DTM_ARISTARCH12_M1243998049_5M |
| Example photometric site | NAC_PHO_E041N1229, King Crater ejecta, 32 images, incidence 13–89° | https://data.lroc.im-ldi.com/lroc/view_rdr/NAC_PHO_E041N1229 |
| ODE (Orbital Data Explorer) — LROC SDR description | NAC DTM + orthophotos at 2–5 m/px; NAC_PHO band description | https://ode.rsl.wustl.edu/moon/pagehelp/Content/Missions_Instruments/LRO/LROC/SDR/Intro.htm |
| ODE footprint search | search products by location with incidence/emission/phase | https://ode.rsl.wustl.edu/moon/coverage/ODE_Coverage.aspx |
| LROC QuickMap | interactive map; draw a point/polygon to find NAC images | https://quickmap.lroc.asu.edu |
| LROC NAC processing guide | image IDs, EDR vs CDR, how to download | https://lroc.im-ldi.com/data/support/downloads/LROC_NAC_Processing_Guide.pdf |
| SLDEM2015 | LOLA + Kaguya TC merged DEM, ~60 m, ±60° lat | http://imbrium.mit.edu/DATA/SLDEM2015/  ·  https://pgda.gsfc.nasa.gov/products/54 |
| Robbins crater database | ~1.3M lunar craters, complete above ~1–2 km | https://astrogeology.usgs.gov/search/map/moon_crater_database_v1_robbins |

## Course
- Course summary "מבוא לראייה חישובית וביולוגית" (Ofir). Page numbers used throughout (`p.XX`).
  Student summary — verify key points against the official slides/lecture notes.
- Shape from Shading chapter: image formation, BRDF, Lambertian surfaces, reflectance map,
  photometric stereo, characteristic strips: p.147–161.

## Literature (verify details before citing in the report)
- Horn, B.K.P. (1975). Obtaining shape from shading information. In *The Psychology of Computer Vision*. — characteristic strips.
- Woodham, R.J. (1980). Photometric method for determining surface orientation from multiple images. *Optical Engineering* 19(1). — photometric stereo.
- Frankot, R.T., Chellappa, R. (1988). A method for enforcing integrability in shape from shading algorithms. *IEEE PAMI*. — Fourier integration.
- Simchony, T., Chellappa, R., Shao, M. (1990). Direct analytical methods for solving Poisson equations in computer vision problems. *IEEE PAMI*. — DCT Poisson integration (`integrate.poisson_dct`).
- Barker, M.K. et al. (2016). A new lunar digital elevation model from the Lunar Orbiter Laser Altimeter and SELENE Terrain Camera. *Icarus*. doi:10.1016/j.icarus.2015.07.039 — SLDEM2015.
- Henriksen, M.R. et al. (2017). Extracting accurate and precise topography from LROC narrow angle camera stereo observations. *Icarus*. — how NAC DTMs are made and their accuracy.
- Robbins, S.J. (2019). A new global database of lunar impact craters >1–2 km. *JGR Planets* 124(4), 871–892.
- Hapke, B. (2012). *Theory of Reflectance and Emittance Spectroscopy*, 2nd ed. — lunar photometry; Lommel-Seeliger law.
