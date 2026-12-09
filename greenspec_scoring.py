"""Deterministic screening index v2. Not a validated LCA or measured footprint."""
import math
import pandas as pd

ICE = 'https://www.greenspec.co.uk/building-design/embodied-energy/'
SCOT = 'https://www.transport.gov.scot/publication/forth-replacement-crossing-sustainability-appraisal-and-carbon-managementreport/j11364-17/'
CEMENT = 'https://pmc.ncbi.nlm.nih.gov/articles/PMC13484486/'
EPA = 'https://www.epa.gov/large-scale-residential-demolition/reuse-and-recycling-opportunities-and-demolition'
WATER = 'https://nepis.epa.gov/Exe/ZyPURL.cgi?Dockey=00000R66.TXT'
STEEL_WATER = 'https://worldsteel.org/wider-sustainability/circular-economy/'
GLASS_WATER = 'https://eur-lex.europa.eu/eli/dec_impl/2012/134/oj/eng'
# Values in kg CO2/kg, MJ/kg. Historical analogs, not claims for selected suppliers.
# Each tuple includes reference match, source and year (of underlying data when known).
REFERENCES = {
 'CON-001': (.159,1.11,'Conventional concrete mix',ICE,'2011'),
 'CON-002': (.132,.97,'25% PFA RC40',ICE,'2011'),
 'CON-003': (.101,.88,'50% GGBS RC40',ICE,'2011'),
 'CON-004': (.83,4.5,'Generic OPC',CEMENT,'2011 ICE (as cited)'),
 'CON-005': (.159,1.11,'Conventional concrete; recycled aggregate benefit not assumed',ICE,'2011'),
 'MAS-001': (.30,3.50,'Aerated block',ICE,'2011'),
 'MAS-002': (.24,3.0,'Common brick',ICE,'2011'),
 'MAS-003': (.116,2.0,'Marble proxy for dimension stone',ICE,'2011'),
 'MET-001': (2.75,35.3,'Primary steel',SCOT,'Historical ICE/HA factors; year not specified'),
 'MET-002': (1.42,21.5,'Average steel section; high recycled content not verified',ICE,'2011'),
 'MET-003': (8.24,155,'General aluminium incl. 33% recycled; primary route not verified',ICE,'2011'),
 'MET-004': (8.24,155,'General aluminium incl. 33% recycled; high recycled content not verified',ICE,'2011'),
 'TIM-001': (.72,10,'General timber excluding sequestration; no reuse credit assumed',ICE,'2011'),
 'TIM-002': (.87,12,'Glue laminated timber',ICE,'2011'),
 'GLA-001': (.85,15,'General glass',ICE,'2011'),
}
# Ordinal screening categories. These numbers are explicit project policy, NOT
# percentages or measured water use. Same rubric is applied to all entries.
RECOVERY = {
 'CON': (5,'Crushing/downcycling into aggregate; separation required'),
 'MAS': (5,'Recovery as fill/aggregate; intact reuse depends on separation'),
 'MET': (8,'Established metal remelting route, subject to separation and local collection'),
 'TIM': (5,'Conditional reuse/reprocessing; treatment, adhesive and grading constraints'),
 'GLA': (5,'Conditional cullet recovery; coatings, contamination and collection constraints'),
}
WATER_ROUTES = {
 'Typical material route': None,
 'Predominantly dry fabrication / assembly': (8,'Predominantly dry fabrication; upstream water not quantified'),
 'Wet processing / cooling / washing': (5,'Process water used; actual net consumption and recirculation unknown'),
 'Water incorporated into product / wet curing': (3,'Water incorporated or used in curing; actual consumption unknown'),
}
RECOVERY_ROUTES = {
 'Typical material route': None,
 'Separated, established recycling or direct reuse route': (8,'User-selected separable recovery route; local availability unverified'),
 'Conditional recovery / downcycling': (5,'User-selected conditional recovery route'),
 'Bonded / contaminated / difficult to separate': (2,'User-selected difficult recovery route'),
}

def number(v):
    try:
        n=float(v)
        return n if math.isfinite(n) and n>=0 else None
    except (TypeError,ValueError): return None

def lower_better(value, low, high):
    # fixed logarithmic anchors; scores clipped to 1–10, positive direction.
    if value<=low: return 10.0
    if value>=high: return 1.0
    return round(10-9*math.log(value/low)/math.log(high/low),1)

def analog_id(row):
    mid=str(row.get('material_id',''))
    if mid in REFERENCES: return mid
    text=' '.join(str(row.get(k,'')) for k in ('material','variant','category')).lower()
    for terms, analog in [(('aluminium','aluminum'),'MET-003'),(('steel','metal'),'MET-001'),(('cement','binder'),'CON-004'),(('concrete',),'CON-001'),(('brick','masonry','ceramic'),'MAS-002'),(('stone',),'MAS-003'),(('timber','wood'),'TIM-002'),(('glass',),'GLA-001')]:
        if any(t in text for t in terms): return analog
    raise ValueError('Choose a comparable reference material for an unclassified material.')

def screening(row, snapshot=None):
    snapshot=snapshot or {}; mid=analog_id(row)
    c,e,match,url,year=REFERENCES[mid]
    if mid.startswith('MET'): wr=(5,'Cooling and processing water; no plant consumption data'); ws=STEEL_WATER if mid in ('MET-001','MET-002') else 'Engineering assumption: metal processing/cooling; supplier data needed'
    elif mid in ('CON-001','CON-002','CON-003','CON-005','MAS-001'): wr=(3,'Mix water and/or curing; actual water consumption unknown'); ws=WATER
    elif mid.startswith('TIM'): wr=(8,'Assumed predominantly dry fabrication; forestry and upstream water excluded'); ws='Engineering assumption; verify supplier process'
    else: wr=(5,'Assumed process water for washing, cooling or forming; actual consumption unknown'); ws=GLASS_WATER if mid=='GLA-001' else 'Engineering assumption; verify supplier process'
    rr=RECOVERY[mid.split('-')[0]]
    if mid=='CON-004': rr=(2,'Binder reacts in use; not directly recovered as cement')
    if mid=='TIM-001': rr=(8,'Reuse route assumed for reclaimed timber; grading and condition required')
    water_choice=snapshot.get('water_route','Typical material route'); recovery_choice=snapshot.get('recovery_route','Typical material route')
    if WATER_ROUTES.get(water_choice): wr=WATER_ROUTES[water_choice]; ws='User-selected process assumption; supplier verification required'
    if RECOVERY_ROUTES.get(recovery_choice): rr=RECOVERY_ROUTES[recovery_choice]
    provenance={}
    vals=[]
    for key,rawcol,ref,lo,hi,unit in [('carbon','carbon_kg_co2_per_kg',c,.05,20,'kg CO2/kg'),('energy','energy_mj_per_kg',e,.5,200,'MJ/kg')]:
        raw=number(row.get(rawcol)); is_custom=bool(snapshot.get('custom_material'))
        if raw is not None and not is_custom:
            value=raw; basis='Supplied published reference (not verified for selected product)'; src=str(row.get('source_url',url)); label=str(row.get('source',match)); yr=str(row.get('reference_year',year)); geo=str(row.get('geography','Not documented')); boundary=str(row.get('life_cycle_boundary','Not documented'))
        else:
            value=ref; basis='Historical material-family proxy estimate'; src=url; label=match; yr=year; geo='UK reference; not UAE-specific'; boundary='Historical production/cradle-to-gate screening; check source scope'
        vals.append(lower_better(value,lo,hi))
        provenance[key]={'basis':basis,'reference_value':value,'unit':unit,'reference':label,'source':src,'year':yr,'geography':geo,'boundary':boundary,'normalisation':f'Log scale: {lo} or less = 10; {hi} or more = 1'}
    carbon,energy=vals; recyclability=float(rr[0]); water=float(wr[0])
    provenance['recyclability']={'basis':'Qualitative recovery-route rubric (not measured %)','reference':rr[1],'source':EPA,'geography':'US guidance; local recovery not verified','year':'Guidance accessed 2026-12-09','normalisation':'2 difficult, 5 conditional/downcycling, 8 established/separable'}
    provenance['water']={'basis':'Qualitative process-water proxy (not L/kg or net consumption)','reference':wr[1],'source':ws,'geography':'Not UAE-specific','year':'Guidance/assumptions reviewed 2026-12-09','normalisation':'3 incorporated/curing, 5 wet/cooling/washing, 8 predominantly dry'}
    return dict(carbon=carbon,recyclability=recyclability,energy=energy,water=water,score=round((carbon+recyclability+energy+water)*2.5,1),rating_status='Estimated screening index — not a measured footprint',rating_evidence=provenance,scoring_method='Screening v2: four equally weighted 1–10 indicators; 10 is favourable. Carbon and energy log-normalised from references; recovery and water are ordinal proxies. No LCA certification.',analog_id=mid)
