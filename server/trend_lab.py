"""Experimental descriptive statistics for fictional simulation ticks only."""
import math
from statistics import median

METRICS = ("hr","spo","sys","temp","rr")
LANGUAGES = ("en","hi","kn")
MIN_POINTS = 6
MAX_POINTS = 10

def finite(v):
    return type(v) in (int,float) and math.isfinite(v)

def summarize(history):
    """Median pairwise slopes and robust deviations; no clinical risk inference."""
    rows = history[-MAX_POINTS:]
    results = {}
    for metric in METRICS:
        by_tick = {r["t"]:r[metric] for r in rows
                   if type(r.get("t")) is int and finite(r.get(metric))}
        points = sorted(by_tick.items())
        if len(points)<MIN_POINTS:
            results[metric]={"state":"insufficient_data","samples":len(points)}
            continue
        # Refuse to characterize discontinuous windows.
        if any(b[0]-a[0]!=1 for a,b in zip(points,points[1:])):
            results[metric]={"state":"discontinuous_data","samples":len(points)}
            continue
        slopes=[(b[1]-a[1])/(b[0]-a[0]) for i,a in enumerate(points) for b in points[i+1:]]
        slope=median(slopes)
        intercept=median([v-slope*t for t,v in points])
        residuals=[v-(intercept+slope*t) for t,v in points]
        center=median(residuals)
        mad=median(abs(x-center) for x in residuals)
        # Flag only deviations relative to synthetic residual variability,
        # with metric-specific numerical floors to avoid division by zero.
        floor=.02 if metric=="temp" else .25
        deviation=abs(residuals[-1]-center)/max(1.4826*mad,floor)
        results[metric]={"state":"ready","samples":len(points),
                         "slope_per_demo_tick":round(slope,4),
                         "residual_deviation":round(deviation,3),
                         "pattern":"unusual_residual" if deviation>=3.5 else "no_unusual_residual",
                         "direction":"rising" if slope>floor/4 else "falling" if slope<-floor/4 else "flat"}
    return results

def describe(metrics, language="en"):
    ready=sum(x["state"]=="ready" for x in metrics.values())
    unusual=sum(x.get("pattern")=="unusual_residual" for x in metrics.values())
    if language=="hi":
        return f"सिमुलेशन में {ready}/5 संकेतों का विश्लेषण उपलब्ध है। {unusual} असामान्य सांख्यिकीय पैटर्न मिले। यह केवल शैक्षणिक विश्लेषण है, चिकित्सा सलाह नहीं।"
    if language=="kn":
        return f"ಸಿಮ್ಯುಲೇಶನ್‌ನಲ್ಲಿ {ready}/5 ಸಂಕೇತಗಳ ವಿಶ್ಲೇಷಣೆ ಲಭ್ಯವಿದೆ. {unusual} ಅಸಾಮಾನ್ಯ ಸಂಖ್ಯಾಶಾಸ್ತ್ರೀಯ ಮಾದರಿಗಳು ಕಂಡುಬಂದಿವೆ. ಇದು ಶೈಕ್ಷಣಿಕ ವಿಶ್ಲೇಷಣೆ ಮಾತ್ರ, ವೈದ್ಯಕೀಯ ಸಲಹೆಯಲ್ಲ."
    return f"Simulation: {ready}/5 metrics have enough contiguous observations; {unusual} unusual statistical residuals. Educational analysis only, not medical advice."
