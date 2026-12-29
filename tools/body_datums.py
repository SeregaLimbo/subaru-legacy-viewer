"""Relative BL reference geometry. Sources and registration in docs/BL5_BODY.md."""
from math import sqrt

# mm measured aft of front stud 17, full transverse width, height above A.
# BS-47..49 and BS-66..67. The longitudinal dimensions are projections.
BOTTOM = {
    80: (-439,926,198), 105: (-175,862,212), 81: (-31,840,212),
    82: (319,746,77), 84: (423,756,17), 89: (680,529,35),
    90: (982,396,18), 94: (1345,343,-9), 98: (2148,1163,75),
    100: (2477,930,164), 102: (2934,970,243), 103: (3091,836,255),
    104: (3445,814,241),
}
# BS-52, 59, 65. Only the transverse separation is prescribed for most
# of these pairs. The fore/aft position of 55 also follows from BS-49.
WIDTHS = {8:900,9:900,15:1258,16:995,17:1104,55:1084,56:1090,
          125:1024,126:1040,130:1442,131:1322}


def point(key,s):
    # Donor axes in units of .9 mm. Register to the front tower and sill bend.
    if key in BOTTOM:
        y,width,h=BOTTOM[key]
        return (s*width/1.8,-1511+y/.9,210+h/.9)
    x=WIDTHS[key]/1.8
    if key in (15,16,17):
        # Actual diagonal distances to the central cowl datum 10, BS-52.
        def fore(k):
            return sqrt({15:639,16:512,17:585}[k]**2-(WIDTHS[k]/2)**2-(.9*52)**2)/.9
        return (s*x,-1511+fore(17)-fore(key),886)
    y,z={8:(-2305,503),9:(-2305,415),
         55:(-1511+2626/.9,751),56:(-1511+2626/.9-126,751),
         125:(1910,569),126:(2136,569),130:(2320,802),131:(2380,671)}[key]
    return (s*x,y,z)
