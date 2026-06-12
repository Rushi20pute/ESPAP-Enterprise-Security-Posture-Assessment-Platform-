REPORT_HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{{ data['report_title'] }}</title>
<style>
@page {
  margin: 2cm;
  @bottom-center { content: "Page " counter(page) " of " counter(pages); font-size: 8pt; color: #888; }
  @top-right { content: "ESPAP"; font-size: 7pt; color: #aaa; }
}
* { margin: 0; padding: 0; box-sizing: border-box; }
body { font-family: 'Segoe UI', 'Helvetica Neue', Arial, sans-serif; color: #1a1a2e; background: #f4f6f9; line-height: 1.5; font-size: 9.5pt; }
.cover-page { page-break-after: always; background: linear-gradient(135deg, #1a1a2e 0%, #16213e 40%, #0f3460 100%); color: #fff; padding: 80px 60px; min-height: 100vh; display: flex; flex-direction: column; justify-content: center; }
.cover-page h1 { font-size: 2.8em; font-weight: 700; margin-bottom: 8px; letter-spacing: 1px; }
.cover-page .subtitle { font-size: 1.3em; color: #a8b2d1; margin-bottom: 24px; }
.cover-page .meta { font-size: 0.95em; color: #8892b0; line-height: 2.2; }
.cover-page .meta strong { color: #ccd6f6; }
.cover-page .classification { margin-top: 50px; padding: 10px 22px; border: 2px solid #e74c3c; display: inline-block; font-weight: 600; font-size: 0.85em; letter-spacing: 2px; }
.container { max-width: 1100px; margin: 0 auto; padding: 30px 20px; }
.section { background: #fff; border-radius: 10px; padding: 28px; margin-bottom: 24px; box-shadow: 0 1px 8px rgba(0,0,0,0.05); page-break-inside: avoid; }
.section h2 { color: #1a1a2e; font-size: 1.3em; margin-bottom: 18px; padding-bottom: 10px; border-bottom: 3px solid #0f3460; }
.section h3 { font-size: 1.1em; color: #2d3436; margin: 16px 0 10px; }
.score-hero { text-align: center; padding: 28px; background: linear-gradient(135deg, #f8f9fa, #eef2f7); border-radius: 14px; margin-bottom: 20px; }
.score-hero .grade { font-size: 3.5em; font-weight: 800; }
.score-hero .score { font-size: 1.6em; font-weight: 600; color: #636e72; }
.score-hero .risk-badge { display: inline-block; padding: 5px 18px; border-radius: 18px; font-size: 0.85em; font-weight: 600; margin-top: 8px; }
.risk-critical { background: #d63031; color: #fff; }
.risk-high { background: #e17055; color: #fff; }
.risk-medium { background: #fdcb6e; color: #2d3436; }
.risk-low { background: #00cec9; color: #fff; }
.risk-informational { background: #00b894; color: #fff; }
.grade-Ap { color: #00b894; } .grade-A { color: #00b894; } .grade-Am { color: #55efc4; }
.grade-Bp { color: #00cec9; } .grade-B { color: #00cec9; } .grade-Bm { color: #81ecec; }
.grade-Cp { color: #fdcb6e; } .grade-C { color: #fdcb6e; } .grade-Cm { color: #ffeaa7; }
.grade-D { color: #e17055; }
.grade-F { color: #d63031; }
.grade-NA { color: #636e72; }
.maturity-bar { background: #ecf0f1; border-radius: 6px; height: 10px; overflow: hidden; margin: 6px 0; }
.maturity-bar-fill { height: 100%; border-radius: 6px; background: linear-gradient(90deg, #d63031, #fdcb6e, #00b894); }
.summary-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; }
.stat-box { text-align: center; padding: 16px; border-radius: 8px; color: #fff; }
.stat-box .stat-value { font-size: 2em; font-weight: 700; }
.stat-box .stat-label { font-size: 0.8em; opacity: 0.9; margin-top: 3px; }
.stat-critical { background: #d63031; }
.stat-high { background: #e17055; }
.stat-medium { background: #fdcb6e; color: #2d3436; }
.stat-low { background: #00cec9; }
.stat-info { background: #74b9ff; }
.module-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr)); gap: 12px; }
.module-card { background: #f8f9fa; border-radius: 10px; padding: 20px 14px; text-align: center; border-top: 4px solid #0f3460; }
.module-card .module-name { font-weight: 600; font-size: 0.9em; text-transform: capitalize; }
.module-card .module-score { font-size: 1em; color: #636e72; margin: 4px 0; }
.module-card .module-grade { font-size: 2em; font-weight: 700; margin: 6px 0; }
.module-card .module-status { font-size: 0.75em; text-transform: uppercase; font-weight: 600; }
.module-card .module-findings { font-size: 0.8em; color: #636e72; }
.finding { padding: 14px 18px; border-left: 4px solid; margin-bottom: 10px; border-radius: 0 8px 8px 0; background: #f8f9fa; page-break-inside: avoid; }
.finding-critical { border-color: #d63031; }
.finding-high { border-color: #e17055; }
.finding-medium { border-color: #fdcb6e; }
.finding-low { border-color: #00cec9; }
.finding-info { border-color: #74b9ff; }
.finding h4 { font-size: 1em; margin-bottom: 5px; }
.finding .evidence { background: #eef2f7; padding: 8px 12px; border-radius: 5px; font-family: 'Courier New', monospace; font-size: 0.8em; margin: 6px 0; overflow-x: auto; white-space: pre-wrap; word-break: break-all; }
.finding .impact-text { color: #e17055; font-size: 0.85em; margin: 5px 0; }
.finding .remediation-text { color: #00b894; font-size: 0.85em; margin: 5px 0; }
.finding .meta { font-size: 0.8em; color: #636e72; line-height: 1.8; }
.severity-badge { display: inline-block; padding: 2px 8px; border-radius: 3px; font-size: 0.7em; font-weight: 600; text-transform: uppercase; }
.sev-critical { background: #d63031; color: #fff; }
.sev-high { background: #e17055; color: #fff; }
.sev-medium { background: #fdcb6e; color: #2d3436; }
.sev-low { background: #00cec9; color: #fff; }
.sev-info { background: #74b9ff; color: #fff; }
.recommendation { padding: 12px 16px; margin-bottom: 8px; border-radius: 6px; background: #f8f9fa; border-left: 4px solid #0f3460; }
.recommendation .rec-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 3px; }
.recommendation .rec-title { font-weight: 600; font-size: 0.9em; }
.recommendation .rec-severity { font-size: 0.75em; }
.recommendation .rec-body { font-size: 0.85em; color: #636e72; }
.compliance-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 12px; }
.compliance-card { background: #f8f9fa; border-radius: 8px; padding: 18px; text-align: center; page-break-inside: avoid; }
.compliance-card .fw-name { font-weight: 600; font-size: 0.85em; margin-bottom: 4px; }
.compliance-card .fw-pct { font-size: 1.8em; font-weight: 700; margin: 6px 0; }
.compliance-card .fw-controls { font-size: 0.75em; color: #636e72; }
.compliance-card .fw-status { font-size: 0.75em; font-weight: 600; text-transform: uppercase; }
.status-compliant { color: #00b894; }
.status-at_risk { color: #e17055; }
.status-non_compliant { color: #d63031; }
.status-not_assessed { color: #636e72; }
table { width: 100%; border-collapse: collapse; font-size: 0.9em; }
th { background: #f4f6f9; padding: 8px; text-align: left; border-bottom: 2px solid #ddd; font-weight: 600; }
td { padding: 7px 8px; border-bottom: 1px solid #ecf0f1; }
.scope-banner { background: #fff3cd; border: 1px solid #ffc107; border-radius: 6px; padding: 10px 16px; margin: 12px 0; font-size: 0.85em; color: #856404; }
.assessment-summary { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
.assessment-summary .col { padding: 0; }
.assessment-summary .col ul { list-style: none; }
.assessment-summary .col li { padding: 4px 0; font-size: 0.85em; border-bottom: 1px solid #f0f0f0; }
.assessment-summary .col li .label { font-weight: 600; color: #2d3436; }
.assessment-summary .col li .value { color: #636e72; }
.confidence-bar { background: #ecf0f1; border-radius: 6px; height: 14px; overflow: hidden; margin: 6px 0; width: 100%; }
.confidence-bar-fill { height: 100%; border-radius: 6px; }
.conf-high { background: linear-gradient(90deg, #00b894, #00cec9); }
.conf-medium { background: linear-gradient(90deg, #fdcb6e, #ffeaa7); }
.conf-low { background: linear-gradient(90deg, #e17055, #fdcb6e); }
.conf-very-low { background: linear-gradient(90deg, #d63031, #e17055); }
.asset-tag { display: inline-block; background: #eef2f7; padding: 2px 8px; border-radius: 3px; font-size: 0.75em; margin: 1px; }
.footer { text-align: center; color: #888; padding: 30px 20px; font-size: 0.8em; }
@media print { body { background: #fff; } .section { box-shadow: none; border: 1px solid #e8e8e8; } .cover-page { -webkit-print-color-adjust: exact; print-color-adjust: exact; } }
</style>
</head>
<body>

<div class="cover-page">
<h1>ESPAP</h1>
<div class="subtitle">Enterprise Security Posture Assessment Platform</div>
<div class="meta">
<strong>Report Type:</strong> {{ data['report_type']|title }} Report<br>
<strong>Target:</strong> {{ data['target']['value'] }} ({{ data['target']['type'] }})<br>
<strong>Assessment Date:</strong> {{ data['target']['scan_date'] }}<br>
<strong>Generated:</strong> {{ data['report_date'] }}<br>
<strong>Overall Grade:</strong> {{ data['overall_grade'] }}<br>
<strong>Overall Score:</strong> {% if data['overall_grade'] == 'N/A' %}N/A{% else %}{{ "%.1f"|format(data['overall_score']) }}{% endif %}<br>
<strong>Risk Level:</strong> {{ data['risk_level'] }}<br>
<strong>Security Maturity:</strong> {{ data['maturity']['name'] if data['maturity'] else 'Not Assessed' }}<br>
<strong>Assessment Confidence:</strong> {{ data['confidence']['confidence_level'] if data.get('confidence') else 'N/A' }}
</div>
<div class="classification">CONFIDENTIAL - FOR AUTHORIZED RECIPIENTS ONLY</div>
</div>

<div class="container">

<div class="section">
<h2>Executive Summary</h2>
{% set exec = data.get('executive_summary', {}) %}
<div class="score-hero">
{% if data['overall_grade'] == 'N/A' %}
<div class="grade grade-NA">N/A</div>
<div class="score">Score: N/A</div>
<div class="risk-badge" style="background: #636e72; color: #fff;">Not Assessed</div>
{% else %}
{% set g = data['overall_grade'] %}
{% set g_class = g[0] if g and g[0] in 'ABCDF' else 'F' %}
{% if g and '+' in g %}{% set g_class = g_class ~ 'p' %}{% elif g and '-' in g %}{% set g_class = g_class ~ 'm' %}{% endif %}
<div class="grade grade-{{ g_class }}">{{ g }}</div>
<div class="score">Score: {{ "%.1f"|format(data['overall_score']) }}/100</div>
<div class="risk-badge risk-{{ data['risk_level']|lower|replace(' ', '-') }}">{{ data['risk_level'] }}</div>
{% endif %}
</div>

{% if data['assessment_scope_limited'] %}
<div class="scope-banner">Assessment Scope Limited: Not all security modules were applicable to this target. Overall score is calculated only from completed modules.</div>
{% endif %}

<div style="margin-bottom: 14px;">
<h3>Security Maturity: {{ data['maturity']['name'] if data['maturity'] else 'Not Assessed' }}</h3>
<div class="maturity-bar"><div class="maturity-bar-fill" style="width: {{ (data['maturity']['progress_to_next'] if data['maturity'] else 0) }}%"></div></div>
<div style="font-size: 0.85em; color: #636e72;">Progress to {{ (data['maturity']['next_level'] if data['maturity'] and data['maturity'].get('next_level') else 'Maximum') }}: {{ "%.1f"|format(data['maturity']['progress_to_next'] if data['maturity'] else 0) }}%</div>
</div>

<div class="summary-grid">
<div class="stat-box stat-critical"><div class="stat-value">{{ data['findings_summary']['critical'] }}</div><div class="stat-label">Critical</div></div>
<div class="stat-box stat-high"><div class="stat-value">{{ data['findings_summary']['high'] }}</div><div class="stat-label">High</div></div>
<div class="stat-box stat-medium"><div class="stat-value">{{ data['findings_summary']['medium'] }}</div><div class="stat-label">Medium</div></div>
<div class="stat-box stat-low"><div class="stat-value">{{ data['findings_summary']['low'] }}</div><div class="stat-label">Low</div></div>
</div>
</div>

{% if exec.get('top_risks') %}
<div class="section">
<h2>Top Risks</h2>
<ul style="list-style: none;">
{% for risk in exec['top_risks'][:10] %}
<li style="padding: 7px 12px; margin: 3px 0; background: #fef0f0; border-radius: 5px; color: #d63031; font-size: 0.9em;">&#10006; {{ risk }}</li>
{% endfor %}
</ul>
</div>
{% endif %}

{% if data.get('recommendations') %}
<div class="section">
<h2>Key Recommendations</h2>
{% for rec in data['recommendations'][:10] %}
<div class="recommendation">
<div class="rec-header">
<span class="rec-title">Priority {{ rec['priority_rank'] }}: {{ rec['title'] }}</span>
<span class="severity-badge sev-{{ rec['severity']|lower }}">{{ rec['severity'] }}</span>
</div>
<div class="rec-body">
<strong>Module:</strong> {{ rec['module']|upper }} &mdash; <strong>Risk Reduction:</strong> {{ rec['risk_reduction'] }}<br>
{{ rec['remediation'] }}
</div>
</div>
{% endfor %}
</div>
{% endif %}

<div class="section">
<h2>Security Layer Breakdown</h2>
<div class="module-grid">
{% for module in data['module_results'] %}
{% set s = module['status'] %}
{% if s == 'not_applicable' %}
<div class="module-card" style="border-top-color: #636e72;">
<div class="module-name">{{ module['module'] }} Security</div>
<div class="module-status" style="color: #636e72;">Not Applicable</div>
<div class="module-grade grade-NA">N/A</div>
<div class="module-score">Score: N/A</div>
</div>
{% elif s == 'failed' %}
<div class="module-card" style="border-top-color: #d63031;">
<div class="module-name">{{ module['module'] }} Security</div>
<div class="module-status" style="color: #d63031;">Failed</div>
<div class="module-grade grade-F">N/A</div>
<div class="module-score">Score: N/A</div>
</div>
{% else %}
{% set mg = module['grade'] %}
{% set mg_class = 'NA' if mg == 'N/A' else (mg[0] if mg and mg[0] in 'ABCDF' else 'F') %}
{% if mg != 'N/A' and '+' in mg %}{% set mg_class = mg_class ~ 'p' %}{% elif mg != 'N/A' and '-' in mg %}{% set mg_class = mg_class ~ 'm' %}{% endif %}
<div class="module-card">
<div class="module-name">{{ module['module'] }} Security</div>
<div class="module-status" style="color: #00b894;">Completed</div>
<div class="module-grade grade-{{ mg_class }}">{{ mg }}</div>
<div class="module-score">Score: {{ module['score'] }}</div>
<div class="module-findings">{{ module.get('findings_count', 0) }} findings</div>
</div>
{% endif %}
{% endfor %}
</div>
</div>

<section class="section" style="page-break-inside: auto;">
<h2>Detailed Findings</h2>
{% if data['findings']|length == 0 %}
<p style="color: #636e72; font-style: italic;">No findings were generated during this assessment.</p>
{% else %}
{% for finding in data['findings'] %}
<div class="finding finding-{{ finding['severity']|lower }}">
<h4>{{ finding['title'] }}</h4>
{% if finding.get('affected_asset') %}<div style="font-size: 0.8em; color: #636e72; margin-bottom: 3px;"><strong>Asset:</strong> {{ finding['affected_asset'] }}</div>{% endif %}
{% if finding.get('evidence') and finding['evidence'] is mapping %}
<div class="evidence">{{ finding['evidence']|tojson }}</div>
{% elif finding.get('evidence') and finding['evidence'] is string %}
<div class="evidence">{{ finding['evidence'] }}</div>
{% endif %}
{% if finding.get('impact') %}<div class="impact-text"><strong>Impact:</strong> {{ finding['impact'] }}</div>{% endif %}
{% if finding.get('description') %}<p style="margin: 3px 0; color: #636e72; font-size: 0.85em;">{{ finding['description'] }}</p>{% endif %}
{% if finding.get('remediation') %}<div class="remediation-text"><strong>Remediation:</strong> {{ finding['remediation'] }}</div>{% endif %}
<div class="meta">
<span class="severity-badge sev-{{ finding['severity']|lower }}">{{ finding['severity'] }}</span>
{% if finding.get('category') %} &mdash; {{ finding['category'] }}{% endif %}
{% if finding.get('cvss_score') %} | CVSS: {{ finding['cvss_score'] }}{% endif %}
{% if finding.get('cve_id') %} | CVE: {{ finding['cve_id'] }}{% endif %}
{% if not finding['is_passed'] %} | <strong style="color: #d63031;">Action Required</strong>{% endif %}
</div>
{% if finding.get('references') and finding['references']|length > 0 %}
<div style="margin-top: 5px; font-size: 0.8em; color: #74b9ff;">
<strong>References:</strong> {{ finding['references']|join(', ') }}
</div>
{% endif %}
</div>
{% endfor %}
{% endif %}
</section>

{% if data.get('compliance') and data['compliance'].get('frameworks') %}
{% set compliance = data['compliance'] %}
<div class="section">
<h2>Compliance Mapping</h2>
<div class="compliance-grid">
{% for fw_key, cov in compliance.get('frameworks', {}).items() %}
<div class="compliance-card">
<div class="fw-name">{{ cov.get('name', fw_key) }}</div>
{% if cov.get('status') == 'not_assessed' or cov.get('coverage_pct') is none %}
<div class="fw-pct status-not_assessed">N/A</div>
<div class="fw-status status-not_assessed">Not Assessed</div>
<div class="fw-controls">No applicable controls</div>
{% else %}
<div class="fw-pct status-{{ cov.get('status', 'non_compliant') }}">{{ cov.get('coverage_pct') }}%</div>
<div class="fw-status status-{{ cov.get('status', 'non_compliant') }}">{{ cov.get('status', 'non_compliant')|replace('_', ' ') }}</div>
<div class="fw-controls">{{ cov.get('passed', 0) }}/{{ cov.get('total', 0) }} controls passed</div>
{% endif %}
</div>
{% endfor %}
</div>
{% if compliance.get('summary') %}
<p style="text-align: center; margin-top: 14px; font-size: 0.85em; color: #636e72;"><em>{{ compliance.get('summary', '') }}</em></p>
{% endif %}
</div>
{% endif %}

<div class="section">
<h2>Assessment Confidence</h2>
{% set conf = data.get('confidence', {}) %}
{% if conf %}
{% set pct = conf.get('confidence_percentage', 0) %}
{% set level = conf.get('confidence_level', 'None') %}
{% set conf_class = 'conf-high' if pct >= 90 else 'conf-medium' if pct >= 60 else 'conf-low' if pct >= 30 else 'conf-very-low' %}
<div style="text-align: center; margin-bottom: 12px;">
<div style="font-size: 2em; font-weight: 700; color: #1a1a2e;">{{ "%.1f"|format(pct) }}%</div>
<div style="font-size: 1.1em; font-weight: 600; color: #636e72;">{{ level }}</div>
</div>
<div class="confidence-bar"><div class="confidence-bar-fill {{ conf_class }}" style="width: {{ pct }}%;"></div></div>
<div style="font-size: 0.85em; color: #636e72; text-align: center; margin-top: 10px;">{{ conf.get('explanation', '') }}</div>
<table style="margin-top: 12px;">
<tr><td style="width: 50%;">Completed Modules</td><td>{{ conf.get('completed_modules', 0) }}/{{ conf.get('applicable_modules', 0) }}</td></tr>
{% if conf.get('failed_modules', 0) > 0 %}<tr><td>Failed Modules</td><td>{{ conf.get('failed_modules', 0) }}</td></tr>{% endif %}
{% if conf.get('not_applicable_modules', 0) > 0 %}<tr><td>Not Applicable</td><td>{{ conf.get('not_applicable_modules', 0) }}</td></tr>{% endif %}
<tr><td>Successful Checks</td><td>{{ conf.get('passed_checks', 0) }}/{{ conf.get('total_checks', 0) }}</td></tr>
</table>
{% else %}
<p style="color: #636e72; font-style: italic;">Confidence data not available.</p>
{% endif %}
</div>

{% if data.get('score_history') %}
<div class="section">
<h2>Score History & Trends</h2>
<table>
<tr><th>Date</th><th style="text-align: center;">Score</th><th style="text-align: center;">Grade</th><th style="text-align: right;">Delta</th></tr>
{% for h in data['score_history'] %}
<tr><td>{{ h.date }}</td><td style="text-align: center;">{{ h.score }}</td><td style="text-align: center;">{{ h.grade }}</td><td style="text-align: right;" class="{% if h.delta and h.delta >= 0 %}delta-positive{% else %}delta-negative{% endif %}">{% if h.delta %}{{ "+" if h.delta >= 0 }}{{ h.delta }}{% else %}N/A{% endif %}</td></tr>
{% endfor %}
</table>
</div>
{% endif %}

<div class="section">
<h2>Assessment Information</h2>
<table>
<tr><td style="width: 200px; font-weight: 600;">Platform</td><td>{{ data['generated_by'] }} v{{ data['version'] }}</td></tr>
<tr><td style="font-weight: 600;">Target</td><td>{{ data['target']['value'] }} ({{ data['target']['type'] }})</td></tr>
<tr><td style="font-weight: 600;">Scan ID</td><td>{{ data['target']['scan_id'] }}</td></tr>
<tr><td style="font-weight: 600;">Assessment Date</td><td>{{ data['target']['scan_date'] }}</td></tr>
<tr><td style="font-weight: 600;">Report Generated</td><td>{{ data['report_date'] }}</td></tr>
{% if data['maturity'] %}
<tr><td style="font-weight: 600;">Maturity Level</td><td>{{ data['maturity']['name'] }} (Level {{ data['maturity']['level'] }}/5)</td></tr>
{% endif %}
</table>
</div>

<div class="footer">
<p>Generated by {{ data['generated_by'] }} v{{ data['version'] }}</p>
<p>Enterprise Security Posture Assessment Platform</p>
<p>Founder: Rushi20Pute</p>
<p>Confidential - For Authorized Recipients Only</p>
<p>&copy; {{ data['report_date'][:4] if data['report_date']|length >= 4 else '' }} ESPAP. All rights reserved.</p>
</div>

</div>
</body>
</html>"""
