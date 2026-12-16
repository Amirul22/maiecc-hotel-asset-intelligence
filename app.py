import io
from pathlib import Path
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title='MAIECC | Hotel Asset Intelligence', page_icon='🏨', layout='wide')
st.markdown('''<style>.block-container{padding-top:1.2rem;max-width:1500px}div[data-testid="stMetric"]{background:#f0f6f8;border:1px solid #c9dce3;padding:13px;border-radius:12px}h1,h2,h3{color:#12374d}</style>''', unsafe_allow_html=True)
st.title('🏨 MAIECC | Hotel Asset Intelligence')
st.caption('PREDICT. OPTIMIZE. DECIDE.  •  Executive Command Centre  •  AUD')

REQUIRED=['year','month','scenario','rooms_available','rooms_sold','rooms_revenue','fb_revenue','other_revenue','departmental_expenses','undistributed_expenses','management_fees','property_costs','capex','labour_cost','labour_hours']
OPTIONAL=['guest_satisfaction']
COSTS=['departmental_expenses','undistributed_expenses','management_fees','property_costs','capex','labour_cost','labour_hours']

def read_data(upload):
    df=pd.read_csv(upload,encoding='utf-8-sig')
    df.columns=df.columns.str.strip().str.lower()
    missing=set(REQUIRED)-set(df.columns)
    if missing: raise ValueError('Missing columns: '+', '.join(sorted(missing)))
    for col in [c for c in REQUIRED if c!='scenario']+[c for c in OPTIONAL if c in df]:
        df[col]=pd.to_numeric(df[col],errors='coerce')
    df['scenario']=df['scenario'].astype(str).str.strip().str.title()
    if df[REQUIRED].isna().any().any(): raise ValueError('Required fields contain missing or nonnumeric values.')
    if not np.isfinite(df[[c for c in REQUIRED if c!='scenario']].to_numpy(dtype=float)).all(): raise ValueError('Non-finite numbers in data.')
    if (df[[c for c in REQUIRED if c not in ('scenario','year','month')]]<0).any().any(): raise ValueError('Use nonnegative values; expenses must be positive.')
    if not df['month'].between(1,12).all() or not (df['month']==df['month'].astype(int)).all(): raise ValueError('Month must be an integer from 1 to 12.')
    if not (df['year']==df['year'].astype(int)).all(): raise ValueError('Year must be an integer.')
    if (df['rooms_sold']>df['rooms_available']).any(): raise ValueError('Rooms sold cannot exceed available room nights.')
    if df.duplicated(['year','month','scenario']).any(): raise ValueError('Duplicate year/month/scenario combinations.')
    if not (df['scenario']=='Actual').any(): raise ValueError('At least one Actual row is required.')
    return df

def aggregate(df):
    a=df.select_dtypes('number').sum().to_dict()
    a['revenue']=a.get('rooms_revenue',0)+a.get('fb_revenue',0)+a.get('other_revenue',0)
    a['gop']=a['revenue']-a['departmental_expenses']-a['undistributed_expenses']
    a['noi']=a['gop']-a['management_fees']-a['property_costs']
    a['fcf']=a['noi']-a['capex']
    return a

def m(v): return f'A${v/1e6:,.2f}M'
def dollars(v): return f'A${v:,.2f}'
def ratio(n,d): return n/d if d else 0

def build_dcf(base, rg, fg, og, eg, mgmt, pg, reserve, discount, exit_cap, sale):
    prev={k:float(base[k]) for k in ['rooms_revenue','fb_revenue','other_revenue','departmental_expenses','undistributed_expenses','property_costs']}
    out=[]
    for t in range(1,12):
        for k,g in [('rooms_revenue',rg),('fb_revenue',fg),('other_revenue',og),('departmental_expenses',eg),('undistributed_expenses',eg),('property_costs',pg)]: prev[k]*=1+g/100
        rev=sum(prev[k] for k in ['rooms_revenue','fb_revenue','other_revenue'])
        gop=rev-prev['departmental_expenses']-prev['undistributed_expenses']
        noi=gop-rev*mgmt/100-prev['property_costs']
        capex=rev*reserve/100
        out.append({'Year':int(base['year'])+t,'Revenue':rev,'GOP':gop,'NOI':noi,'CAPEX':capex,'FCF':noi-capex})
    d=pd.DataFrame(out)
    operating=sum(d.iloc[t-1]['FCF']/(1+discount)**t for t in range(1,11))
    terminal=d.iloc[10]['NOI']/exit_cap*(1-sale)
    return d.iloc[:10].copy(),float(operating),float(terminal/(1+discount)**10),float(d.iloc[10]['NOI'])

sample_path=Path(__file__).parent/'hotel_monthly_sample.csv'
with st.sidebar:
    st.header('Control centre')
    uploaded=st.file_uploader('Upload hotel monthly P&L (CSV)',type='csv')
    if sample_path.exists():
        st.download_button('Download sample CSV',sample_path.read_bytes(),'hotel_monthly_sample.csv','text/csv')
    st.caption('CSV: year, month, scenario, room nights, departmental revenue/expenses, CAPEX, labour cost and hours.')
try:
    if uploaded is not None: data=read_data(uploaded)
    elif sample_path.exists(): data=read_data(sample_path)
    else: st.error('Upload a monthly CSV to begin.'); st.stop()
except (ValueError,UnicodeError,pd.errors.ParserError) as e:
    st.error(f'CSV validation failed: {e}'); st.stop()

with st.sidebar:
    audience=st.selectbox('Audience',['Executive Team','Owners','Investors','Operators'])
    years=sorted(data.loc[data.scenario=='Actual','year'].astype(int).unique(),reverse=True)
    year=st.selectbox('Reporting year',years)
    available_months=sorted(data.loc[(data.scenario=='Actual')&(data.year==year),'month'].astype(int).unique())
    end_month=st.selectbox('Through month',available_months,index=len(available_months)-1)
    st.divider()
    st.subheader('DCF assumptions')
    rg=st.slider('Rooms growth %',-10.,15.,3.,.5)
    fg=st.slider('F&B growth %',-10.,15.,2.5,.5)
    og=st.slider('Other revenue growth %',-10.,15.,2.,.5)
    eg=st.slider('Operating cost growth %',-5.,15.,2.,.5)
    mgmt=st.slider('Management fee % revenue',0.,8.,2.,.25)
    pg=st.slider('Property cost growth %',-5.,15.,2.,.5)
    reserve=st.slider('Annual CAPEX % revenue',0.,12.,5.,.5)
    discount=st.slider('Discount rate %',5.,20.,11.,.5)/100
    exit_cap=st.slider('Exit cap rate %',5.,15.,8.,.5)/100
    sale=st.slider('Exit selling costs %',0.,5.,1.,.25)/100
    st.divider()
    st.subheader('Value creation levers')
    revenue_uplift=st.slider('Revenue improvement %',0.,10.,2.,.5)/100
    labour_save=st.slider('Labour cost saving %',0.,15.,4.,.5)/100
    other_save=st.slider('Other operating cost saving %',0.,10.,2.,.5)/100

current=data[(data.year==year)&(data.month<=end_month)]
actual=current[current.scenario=='Actual']; budget=current[current.scenario=='Budget']; prior=current[current.scenario=='Last Year']
a=aggregate(actual); b=aggregate(budget) if len(budget) else None; p=aggregate(prior) if len(prior) else None
st.info(f'{audience} view  |  {year} January–{end_month:02d}  |  '+('Uploaded data' if uploaded else 'SYNTHETIC DEMONSTRATION DATA'))

# Annual DCF base: latest complete actual year, otherwise annualize latest year-to-date.
actual_all=data[data.scenario=='Actual']
annual_years=[int(y) for y,g in actual_all.groupby('year') if set(g.month.astype(int))==set(range(1,13))]
if annual_years:
    base_year=max(annual_years); base=aggregate(actual_all[actual_all.year==base_year]); base['year']=base_year
    base_note=f'Using latest complete actual year ({base_year}) as DCF base.'
else:
    latest=int(actual_all.year.max()); subset=actual_all[actual_all.year==latest]; base=aggregate(subset)
    factor=12/len(subset)
    for key in ['rooms_revenue','fb_revenue','other_revenue','departmental_expenses','undistributed_expenses','property_costs']:
        base[key]*=factor
    base['year']=latest
    base_note=f'No complete year available. Annualized {len(subset)} observed months in {latest} (simple run rate; ignores seasonality).'
forecast,pv_fcf,pv_exit,terminal_noi=build_dcf(base,rg,fg,og,eg,mgmt,pg,reserve,discount,exit_cap,sale)
value=pv_fcf+pv_exit

st.subheader('01  |  Executive performance')
metrics=[('Revenue',m(a['revenue']),'revenue'),('GOP',m(a['gop']),'gop'),('GOP Margin',f"{ratio(a['gop'],a['revenue']):.1%}",None),('NOI',m(a['noi']),'noi'),('RevPAR',dollars(ratio(a['rooms_revenue'],a['rooms_available'])),None),('GOPPAR',dollars(ratio(a['gop'],a['rooms_available'])),None),('Labour Cost %',f"{ratio(a['labour_cost'],a['revenue']):.1%}",None),('10Y DCF Value',m(value),None)]
for start in (0,4):
    cols=st.columns(4)
    for col,(label,val,key) in zip(cols,metrics[start:start+4]):
        delta=(a[key]-b[key])/abs(b[key])*100 if key and b and b[key] else None
        col.metric(label,val,delta=f'{delta:+.1f}% vs budget' if delta is not None else None)

left,right=st.columns([1.15,1])
with left:
    st.subheader('02  |  Financial performance')
    chart=[]
    for scenario in ['Actual','Budget','Last Year']:
        subset=current[current.scenario==scenario]
        for month,g in subset.groupby('month'):
            x=aggregate(g)
            chart.extend([{'Month':int(month),'Scenario':scenario,'Metric':k,'AUD':x[k]} for k in ['revenue','gop','noi']])
    if chart:
        metric=st.selectbox('Trend metric',['revenue','gop','noi'],format_func=str.upper)
        st.plotly_chart(px.line(pd.DataFrame(chart).query('Metric == @metric'),x='Month',y='AUD',color='Scenario',markers=True),width='stretch')
    comparisons=[]
    for label,key in [('Revenue','revenue'),('GOP','gop'),('NOI','noi')]:
        comparisons.append({'Metric':label,'Actual':a[key],'Budget':b[key] if b else np.nan,'Last Year':p[key] if p else np.nan})
    st.dataframe(pd.DataFrame(comparisons).style.format({'Actual':'A${:,.0f}','Budget':'A${:,.0f}','Last Year':'A${:,.0f}'}),hide_index=True,width='stretch')
with right:
    st.subheader('03  |  Productivity and quality')
    productivity=pd.DataFrame([
        ['Occupancy',f"{ratio(a['rooms_sold'],a['rooms_available']):.1%}"],
        ['ADR',dollars(ratio(a['rooms_revenue'],a['rooms_sold']))],
        ['TRevPAR',dollars(ratio(a['revenue'],a['rooms_available']))],
        ['Revenue per labour hour',dollars(ratio(a['revenue'],a['labour_hours']))],
        ['GOP per labour hour',dollars(ratio(a['gop'],a['labour_hours']))],
        ['Labour hours per occupied room',f"{ratio(a['labour_hours'],a['rooms_sold']):.2f}"],
        ['Labour cost %',f"{ratio(a['labour_cost'],a['revenue']):.1%}"]],columns=['Indicator','Result'])
    st.dataframe(productivity,hide_index=True,width='stretch')
    if 'guest_satisfaction' in actual.columns:
        st.metric('Average guest satisfaction score',f"{actual['guest_satisfaction'].mean():.1f} / 100")
    mix=pd.DataFrame({'Department':['Rooms','F&B','Other'],'Revenue':[a['rooms_revenue'],a['fb_revenue'],a['other_revenue']]})
    st.plotly_chart(px.pie(mix,names='Department',values='Revenue',hole=.5,title='Revenue composition'),width='stretch')

st.subheader('04  |  Asset value creation')
# Avoid double-counting labour cost: labour is a component of departmental/undistributed costs.
other_operating=max(0,a['departmental_expenses']+a['undistributed_expenses']-a['labour_cost'])
benefits={'Revenue growth (before incremental costs)':a['revenue']*revenue_uplift,
          'Labour productivity':a['labour_cost']*labour_save,
          'Non-labour operating efficiency':other_operating*other_save}
annual_benefit=sum(benefits.values())
value_uplift=annual_benefit/exit_cap
x,y,z=st.columns(3)
x.metric('Illustrative annual NOI opportunity',m(annual_benefit))
y.metric('Capitalized value opportunity',m(value_uplift))
z.metric('Value uplift / room',dollars(value_uplift/max(1,round(a['rooms_available']/max(1,sum(pd.Period(f'{year}-{int(mm):02d}').days_in_month for mm in actual['month']))))))
st.plotly_chart(px.bar(pd.DataFrame({'Initiative':list(benefits),'Annual impact':list(benefits.values())}),x='Initiative',y='Annual impact',title='Illustrative value creation bridge'),width='stretch')
st.caption('Revenue uplift is assumed to convert fully to NOI for this demonstration; adjust for incremental variable costs before investment use. Value uplift is capitalized at exit cap rate, not a DCF increment. No implementation costs included.')

st.subheader('05  |  10-year investment valuation')
st.caption(base_note)
c1,c2,c3,c4=st.columns(4)
c1.metric('PV: 10 years FCF',m(pv_fcf));c2.metric('PV: terminal proceeds',m(pv_exit));c3.metric('DCF asset value',m(value));c4.metric('Terminal year-11 NOI',m(terminal_noi))
st.plotly_chart(px.line(forecast,x='Year',y=['Revenue','GOP','NOI','FCF'],markers=True,title='10-year operating forecast'),width='stretch')
with st.expander('View 10-year cash flows and sensitivity',expanded=True):
    st.dataframe(forecast.style.format({k:'A${:,.0f}' for k in ['Revenue','GOP','NOI','CAPEX','FCF']}),hide_index=True,width='stretch')
    sensitivity=[]
    for dr in [discount-.02,discount-.01,discount,discount+.01,discount+.02]:
        if dr<=0:continue
        row={'Discount rate':f'{dr:.1%}'}
        for cr in [exit_cap-.02,exit_cap-.01,exit_cap,exit_cap+.01,exit_cap+.02]:
            if cr<=0:continue
            pv=sum(forecast.iloc[t-1]['FCF']/(1+dr)**t for t in range(1,11))
            row[f'{cr:.1%}']= (pv+terminal_noi/cr*(1-sale)/(1+dr)**10)/1e6
        sensitivity.append(row)
    sensitivity_df=pd.DataFrame(sensitivity).set_index('Discount rate')
    st.caption('DCF sensitivity, AUD millions: rows = discount rate, columns = exit cap rate')
    st.dataframe(sensitivity_df.style.format('{:,.1f}'),width='stretch')

st.subheader('06  |  Consultant action priorities')
recommendations=[]
if b and b['revenue'] and a['revenue']<b['revenue']:
    recommendations.append(('HIGH','Revenue below budget','Review channel mix, ADR, demand calendar and segment contribution.'))
if b and a['gop']<b['gop']:
    recommendations.append(('HIGH','GOP below budget','Build departmental variance bridge and review controllable costs.'))
if ratio(a['labour_cost'],a['revenue'])>.30:
    recommendations.append(('MEDIUM','Labour intensity above illustrative 30% trigger','Match rosters to occupied rooms, covers and service requirements.'))
if ratio(a['gop'],a['revenue'])<.30:
    recommendations.append(('MEDIUM','GOP margin below illustrative 30% trigger','Review departmental contribution and undistributed cost base.'))
if not recommendations:
    recommendations.append(('MONITOR','No rule-based exception triggered','Continue tracking forecast accuracy, cash flow and service quality.'))
rec=pd.DataFrame(recommendations,columns=['Priority','Finding','Recommended action'])
st.dataframe(rec,hide_index=True,width='stretch')
st.caption('Triggers are illustrative and not market benchmarks. Recommendations require local operational validation.')

report=io.BytesIO()
with pd.ExcelWriter(report,engine='openpyxl') as writer:
    actual.to_excel(writer,sheet_name='Actual data',index=False)
    pd.DataFrame(comparisons).to_excel(writer,sheet_name='Executive KPIs',index=False)
    forecast.to_excel(writer,sheet_name='DCF forecast',index=False)
    sensitivity_df.to_excel(writer,sheet_name='DCF sensitivity')
    rec.to_excel(writer,sheet_name='Action priorities',index=False)
st.download_button('⬇ Download executive analysis (Excel)',report.getvalue(),f'MAIECC_Executive_{year}_{end_month:02d}.xlsx',mime='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
st.warning('Consulting prototype, not a certified valuation. Demo data is synthetic. Uploaded files are processed in-session. Avoid confidential client data on a public demo. DCF excludes taxes, financing, working capital and acquisition costs; CAPEX and terminal NOI conventions must be validated. Historical comparisons depend on the uploaded scenario rows.')
st.caption('© MAIECC Global  |  Predict. Optimize. Decide.')
