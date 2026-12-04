"""Two explicit prospective native matrices; no arbitrary sweep or relaxed limits."""
def matrix(finer):
    if type(finer) is not bool:raise ValueError('Explicit boolean protocol required.')
    subdivisions=[4,8,16] if finer else [1,2,4]
    levels=['n'+str(n) for n in subdivisions]
    if not finer:levels.insert(0,'legacy')
    total=sum(subdivisions)+(0 if finer else 1)
    return dict(Levels=levels,Subdivisions=subdivisions,ExpectedNativeCases=7*len(levels),
        ExpectedPhysicalSteps=56*total,ExpectedPointForces=490*total,ExpectedConstraintMoments=196*total,
        ExpectedSpatialPaths=196*sum(subdivisions),ExpectedPowerRecords=49*sum(subdivisions),
        ExpectedTemporalRows=14*(7*sum(subdivisions)-3))
