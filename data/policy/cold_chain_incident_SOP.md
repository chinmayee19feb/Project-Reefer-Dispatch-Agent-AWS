# Cold-Chain Incident SOP (v1)

## 1. Temperature control
Fresh perishables travel between 0.0 °C and 4.0 °C. A reading of `IOT_TEMP_VAL_C` above 4.0 °C is a **cold-chain breach**:
contact the driver at once and restart the auxiliary cooling unit. If the delay to destination exceeds one hour,
divert to the nearest emergency cold-storage facility.

## 2. Port congestion
When `PRT_CNG_LVL` at Los Angeles / Long Beach exceeds 7.0, standard routing is suspended: do not hold freight at
the port; divert active shipments to the inland overflow depot for cross-docking.

## 3. Escalation tiers
Tier 1: the dispatcher on shift handles the incident using sections 1 and 2.
Tier 2: any shipment classified `High Risk` (`RISK_CLS_TXT`) with `DELAY_PROB_DEC` above 0.65 is escalated to the
Tier 2 Logistics Manager, who may reroute or cancel the shipment.
