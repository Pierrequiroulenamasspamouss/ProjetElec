import math
import numpy as np
import csv


# Importation du modèle de données
from data import *
from fourier import *

def compute_all_results():
    """Calcule l'ensemble des calculs de bilan de puissance et d'énergie."""
    # Energie cuisine 
    cuisine_e_day = sum(m.daily_energy_active_wh for m in CUISINE_MACHINES)
    cuisine_e_year = sum(m.annual_energy_active_kwh for m in CUISINE_MACHINES)

    # Energie eclairage 
    eclairage_e_day = sum(m.daily_energy_active_wh for m in ECLAIRAGE_MACHINES)
    eclairage_e_year = sum(m.annual_energy_active_kwh for m in ECLAIRAGE_MACHINES)
    
    # Energie atelier
    atelier_p_abs = sum(m.active_power_absorbed for m in ATELIER_MACHINES)
    atelier_q = sum(m.reactive_power for m in ATELIER_MACHINES)
    atelier_s = math.sqrt(atelier_p_abs**2 + atelier_q**2)
    atelier_cos_phi = atelier_p_abs / atelier_s if atelier_s > 0 else 1.0
    atelier_e_day = sum(m.daily_energy_active_wh for m in ATELIER_MACHINES)
    atelier_e_year = sum(m.annual_energy_active_kwh for m in ATELIER_MACHINES)
    
    # Energie cuisine + eclairage (pas les gros conso)
    auxiliaires_e_day = cuisine_e_day + eclairage_e_day
    auxiliaires_e_year = cuisine_e_year + eclairage_e_year

    # Charge des voitures. 
    ev_e_day = ev_system.daily_energy_kwh * 1000.0  # Wh/jour
    ev_e_year = ev_system.annual_energy_kwh


    # Consommation globale
    total_daily_wh = auxiliaires_e_day + atelier_e_day + ev_e_day
    total_annual_kwh = auxiliaires_e_year + atelier_e_year + ev_e_year

    # Dimensionnement raccordement (puissance appelée simultanée)
    
    # conso de P
    total_p_abs_all = sum(m.active_power_absorbed for m in ALL_MACHINES) + ev_system.charging_power_w
    
    # conso de Q
    total_q_all = sum(m.reactive_power for m in ALL_MACHINES) + (ev_system.charging_power_w * math.tan(math.acos(ev_system.cos_phi)))
    
    # conso de S -> P²+Q² = S²
    total_s_all = math.sqrt(total_p_abs_all**2 + total_q_all**2)
    
    # S / 3V = S / sqrt(3)*U -> calculs sur feuille  
    current_tri_max = total_s_all / (math.sqrt(3.0) * 400.0)

    # on doit souscrire à la conso max, puisque on a pas de batteries pour apporter l'excédentaire en pics de conso
    s_souscrite_kva = total_s_all / 1000.0
    i_souscrit_a = current_tri_max

    #  --- SOLAIRE ET DIMENSIONNEMENT PANNEAUX ---

    target_solar_kwh = total_annual_kwh * solar_system.target_production_share
    required_peak_power_w = (target_solar_kwh * 1000.0) / solar_system.annual_sun_hours
    panel_count = math.ceil(required_peak_power_w / solar_system.panel_peak_power_w)
    actual_solar_peak_power_w = panel_count * solar_system.panel_peak_power_w
    actual_solar_production_kwh = (actual_solar_peak_power_w * solar_system.annual_sun_hours) / 1000.0
    solar_surface_m2 = panel_count * solar_system.panel_surface_m2

    # Calcul avec cos phi modifié a 0,95
    atelier_qc = atelier_q - atelier_p_abs * math.tan(math.acos(cos_phi_cible))
    c_atelier = atelier_qc/(3*2*math.pi* frequence * U_reseau**2)

    total_q_comp = total_q_all - atelier_qc
    total_s_comp = math.sqrt(total_p_abs_all**2 + total_q_comp**2)
    current_comp = total_s_comp / (math.sqrt(3) * U_reseau)

    #calcul du Z equivalent de toutes les impédanceces triphasées en parralele
    tri_atelier = [m for m in ATELIER_MACHINES if m.power_type == "tri"]
    z_eq_atelier = 1/sum(1/m.z_complex for m in tri_atelier)

    return {
        "cuisine_e_day": cuisine_e_day,
        "cuisine_e_year": cuisine_e_year,
        "eclairage_e_day": eclairage_e_day,
        "eclairage_e_year": eclairage_e_year,
        "auxiliaires_e_day": auxiliaires_e_day,
        "auxiliaires_e_year": auxiliaires_e_year,
        "atelier_p_abs": atelier_p_abs,
        "atelier_q": atelier_q,
        "atelier_s": atelier_s,
        "atelier_cos_phi": atelier_cos_phi,
        "atelier_e_day": atelier_e_day,
        "atelier_e_year": atelier_e_year,
        "ev_e_year": ev_e_year,
        "ev_e_day": ev_e_day,
        "total_annual_kwh": total_annual_kwh,
        "total_daily_wh": total_daily_wh,
        "total_p_abs_all": total_p_abs_all,
        "total_q_all": total_q_all,
        "total_s_all": total_s_all,
        "current_tri_max": current_tri_max,
        "s_souscrite_kva": s_souscrite_kva,
        "i_souscrit_a": i_souscrit_a,
        "target_solar_kwh": target_solar_kwh,
        "required_peak_power_w": required_peak_power_w,
        "panel_count": panel_count,
        "actual_solar_peak_power_w": actual_solar_peak_power_w,
        "actual_solar_production_kwh": actual_solar_production_kwh,
        "solar_surface_m2": solar_surface_m2,

        "atelier_qc" : atelier_qc,
        "c_atelier" : c_atelier,
        "total_s_comp" : total_s_comp,
        "total_q_comp" : total_q_comp,
        "current_comp" : current_comp,

        "z_eq_atelier": z_eq_atelier,

    }




def generate_latex_results_file(res: dict, cur: dict):
    """Généré par IA : Génère un fichier results.tex contenant toutes les macros et variables prêtes pour LaTeX. """
    tex_path = SIM_DIR / "results.tex"
    with open(tex_path, "w", encoding="utf-8") as f:
        f.write("% ======================================================================\n")
        f.write("% FICHIER GÉNÉRÉ AUTOMATIQUEMENT PAR simulations/main.py\n")
        f.write("% Ne pas modifier manuellement. Relancer 'python simulations/main.py'\n")
        f.write("% ======================================================================\n\n")

        f.write("% --- Cuisine ---\n")
        f.write(f"\\newcommand{{\\ValTCafetiere}}{{{cafetiere.daily_runtime_hours:.2f}}}\n")
        f.write(f"\\newcommand{{\\ValECafetiere}}{{{cafetiere.active_power_absorbed * cafetiere.daily_runtime_hours:.0f}}}\n")
        f.write(f"\\newcommand{{\\ValECafetiereVeille}}{{{cafetiere.daily_energy_active_wh:.1f}}}\n")

        f.write(f"\\newcommand{{\\ValTBouilloire}}{{{bouilloire.daily_runtime_hours:.3f}}}\n")
        f.write(f"\\newcommand{{\\ValEBouilloire}}{{{bouilloire.daily_energy_active_wh:.1f}}}\n")

        f.write(f"\\newcommand{{\\ValTMicroOndes}}{{{micro_ondes.daily_runtime_hours:.2f}}}\n")
        f.write(f"\\newcommand{{\\ValEMicroOndes}}{{{micro_ondes.daily_energy_active_wh:.1f}}}\n")

        f.write(f"\\newcommand{{\\ValTTaque}}{{{taque_electrique.daily_runtime_hours:.2f}}}\n")
        f.write(f"\\newcommand{{\\ValETaque}}{{{taque_electrique.daily_energy_active_wh:.1f}}}\n")

        f.write(f"\\newcommand{{\\ValTBoiler}}{{{boiler_sous_evier.daily_runtime_hours:.1f}}}\n")
        f.write(f"\\newcommand{{\\ValEBoiler}}{{{boiler_sous_evier.daily_energy_active_wh:.0f}}}\n")

        f.write(f"\\newcommand{{\\ValECuisineTotal}}{{{res['cuisine_e_day']:.1f}}}\n")
        f.write(f"\\newcommand{{\\ValECuisineTotalKWh}}{{{res['cuisine_e_year']:.1f}}}\n\n")

        f.write("% --- Éclairage ---\n")
        f.write(f"\\newcommand{{\\ValPLED}}{{{tubes_led.power_nominal:.0f}}}\n")
        f.write(f"\\newcommand{{\\ValELED}}{{{tubes_led.daily_energy_active_wh:.0f}}}\n")
        f.write(f"\\newcommand{{\\ValPFluo}}{{{tubes_fluo_t5.power_nominal:.0f}}}\n")
        f.write(f"\\newcommand{{\\ValEFluo}}{{{tubes_fluo_t5.daily_energy_active_wh:.0f}}}\n")
        f.write(f"\\newcommand{{\\ValEEclairageTotal}}{{{res['eclairage_e_day']:.1f}}}\n")
        f.write(f"\\newcommand{{\\ValEEclairageTotalKWh}}{{{res['eclairage_e_year']:.1f}}}\n\n")

        f.write("% --- Auxiliaires Totaux ---\n")
        f.write(f"\\newcommand{{\\ValETotalAuxWh}}{{{res['auxiliaires_e_day']:.1f}}}\n")
        f.write(f"\\newcommand{{\\ValETotalAuxKWh}}{{{res['auxiliaires_e_day'] / 1000.0:.2f}}}\n")
        f.write(f"\\newcommand{{\\ValETotalAuxAnKWh}}{{{res['auxiliaires_e_year']:.1f}}}\n\n")

        f.write("% --- Machines d'atelier ---\n")
        for m in ATELIER_MACHINES:
            safe_id = m.name.lower().replace(" ", "").replace("à", "a").replace("é", "e").replace("è", "e")
            f.write(f"% {m.name}\n")
            f.write(f"\\newcommand{{\\ValPn{safe_id}}}{{{m.base_power_w:.0f}}}\n")
            f.write(f"\\newcommand{{\\ValRpm{safe_id}}}{{{m.rpm if m.rpm is not None else 0}}}\n")
            f.write(f"\\newcommand{{\\ValCosPhi{safe_id}}}{{{m.cos_phi:.2f}}}\n")
            f.write(f"\\newcommand{{\\ValEta{safe_id}}}{{{m.efficiency:.3f}}}\n")
            f.write(f"\\newcommand{{\\ValCharge{safe_id}}}{{{int(m.load_factor * 100)}}}\n")
            f.write(f"\\newcommand{{\\ValDuree{safe_id}}}{{{m.daily_runtime_hours:.2f}}}\n")
            f.write(f"\\newcommand{{\\ValPabs{safe_id}}}{{{m.active_power_absorbed:.1f}}}\n")
            f.write(f"\\newcommand{{\\ValQ{safe_id}}}{{{m.reactive_power:.1f}}}\n")
            f.write(f"\\newcommand{{\\ValI{safe_id}}}{{{m.current:.2f}}}\n")
            f.write(f"\\newcommand{{\\ValEDay{safe_id}}}{{{m.daily_energy_active_wh:.1f}}}\n")
            f.write(f"\\newcommand{{\\ValEYear{safe_id}}}{{{m.annual_energy_active_kwh:.1f}}}\n")

        f.write("% --- Atelier ---\n")
        atelier_pn_total = sum(m.base_power_w for m in ATELIER_MACHINES)
        f.write(f"\\newcommand{{\\ValPnAtelierTotal}}{{{atelier_pn_total:.0f}}}\n")
        f.write(f"\\newcommand{{\\ValPabsAtelierTotal}}{{{res['atelier_p_abs']:.1f}}}\n")
        f.write(f"\\newcommand{{\\ValQAtelierTotal}}{{{res['atelier_q']:.1f}}}\n")
        f.write(f"\\newcommand{{\\ValSAtelierTotal}}{{{res['atelier_s']:.1f}}}\n")
        f.write(f"\\newcommand{{\\ValCosPhiAtelier}}{{{res['atelier_cos_phi']:.2f}}}\n")
        f.write(f"\\newcommand{{\\ValEAtelierDay}}{{{res['atelier_e_day']:.1f}}}\n")
        f.write(f"\\newcommand{{\\ValEAtelierYear}}{{{res['atelier_e_year']:.1f}}}\n\n")
        f.write(f"\\newcommand{{\\Zatelier}}{{{res['z_eq_atelier']:.1f}}}\n\n")
                

        f.write("% --- Bornes VE ---\n")
        f.write(f"\\newcommand{{\\ValEVeAnWh}}{{{res['ev_e_year'] * 1000.0:.0f}}}\n")
        f.write(f"\\newcommand{{\\ValEVeAnKWh}}{{{res['ev_e_year']:.0f}}}\n")
        f.write(f"\\newcommand{{\\ValEVeDayWh}}{{{res['ev_e_day']:.0f}}}\n")
        f.write(f"\\newcommand{{\\ValEVeDayKWh}}{{{res['ev_e_day'] / 1000.0:.1f}}}\n\n")

        f.write("% --- Consommation globale annuelle ---\n")
        tot_an = res['total_annual_kwh']
        pct_cuisine = (res['cuisine_e_year'] / tot_an * 100.0) if tot_an > 0 else 0.0
        pct_eclairage = (res['eclairage_e_year'] / tot_an * 100.0) if tot_an > 0 else 0.0
        pct_atelier = (res['atelier_e_year'] / tot_an * 100.0) if tot_an > 0 else 0.0
        pct_ve = (res['ev_e_year'] / tot_an * 100.0) if tot_an > 0 else 0.0
        f.write(f"\\newcommand{{\\ValPctCuisine}}{{{pct_cuisine:.1f}}}\n")
        f.write(f"\\newcommand{{\\ValPctEclairage}}{{{pct_eclairage:.1f}}}\n")
        f.write(f"\\newcommand{{\\ValPctAtelier}}{{{pct_atelier:.1f}}}\n")
        f.write(f"\\newcommand{{\\ValPctVE}}{{{pct_ve:.1f}}}\n")
        f.write(f"\\newcommand{{\\ValETotalAnKWh}}{{{tot_an:.1f}}}\n")
        f.write(f"\\newcommand{{\\ValETotalAnMWh}}{{{tot_an / 1000.0:.2f}}}\n")
        f.write(f"\\newcommand{{\\ValETotalJourKWh}}{{{res['total_daily_wh'] / 1000.0:.2f}}}\n\n")

        f.write("% --- Dimensionnement Raccordement ---\n")
        f.write(f"\\newcommand{{\\ValPInstalledKW}}{{{res['total_p_abs_all'] / 1000.0:.1f}}}\n")
        f.write(f"\\newcommand{{\\ValSInstalledKVA}}{{{res['total_s_all'] / 1000.0:.1f}}}\n")
        f.write(f"\\newcommand{{\\ValIMaxTotalA}}{{{res['current_tri_max']:.1f}}}\n")
        f.write(f"\\newcommand{{\\ValSSouscriteKVA}}{{{res['s_souscrite_kva']:.1f}}}\n")
        f.write(f"\\newcommand{{\\ValISouscritA}}{{{res['i_souscrit_a']:.1f}}}\n\n")

        f.write("% --- Compensation Réactive (Condensateurs - calcul Gauthier) ---\n")
        cos_phi_avant = (res['total_p_abs_all'] / res['total_s_all']) if res['total_s_all'] > 0 else 1.0
        cap_delta_uf = res['c_atelier'] * 1e6
        cap_star_uf = cap_delta_uf * 3.0
        f.write(f"\\newcommand{{\\ValCosPhiAvant}}{{{cos_phi_avant:.2f}}}\n")
        f.write(f"\\newcommand{{\\ValQAvantKVar}}{{{res['total_q_all'] / 1000.0:.2f}}}\n")
        f.write(f"\\newcommand{{\\ValQApresKVar}}{{{res['total_q_comp'] / 1000.0:.2f}}}\n")
        f.write(f"\\newcommand{{\\ValQCompKVar}}{{{res['atelier_qc'] / 1000.0:.2f}}}\n")
        f.write(f"\\newcommand{{\\ValCapDeltaUF}}{{{cap_delta_uf:.1f}}}\n")
        f.write(f"\\newcommand{{\\ValCapStarUF}}{{{cap_star_uf:.1f}}}\n")
        f.write(f"\\newcommand{{\\ValSApresCompKVA}}{{{res['total_s_comp'] / 1000.0:.1f}}}\n")
        f.write(f"\\newcommand{{\\ValIApresCompA}}{{{res['current_comp']:.1f}}}\n\n")

        f.write("% --- Photovoltaïque ---\n")
        solar_share = (res['actual_solar_production_kwh'] / tot_an * 100.0) if tot_an > 0 else 0.0
        f.write(f"\\newcommand{{\\ValSolarTargetKWh}}{{{res['target_solar_kwh']:.1f}}}\n")
        f.write(f"\\newcommand{{\\ValSolarRequiredWc}}{{{res['required_peak_power_w']:.1f}}}\n")
        f.write(f"\\newcommand{{\\ValSolarRequiredKWc}}{{{res['required_peak_power_w'] / 1000.0:.2f}}}\n")
        f.write(f"\\newcommand{{\\ValSolarPanelCount}}{{{res['panel_count']}}}\n")
        f.write(f"\\newcommand{{\\ValSolarActualPeakW}}{{{res['actual_solar_peak_power_w']:.0f}}}\n")
        f.write(f"\\newcommand{{\\ValSolarActualKWc}}{{{res['actual_solar_peak_power_w'] / 1000.0:.2f}}}\n")
        f.write(f"\\newcommand{{\\ValSolarActualProdKWh}}{{{res['actual_solar_production_kwh']:.1f}}}\n")
        f.write(f"\\newcommand{{\\ValSolarActualShare}}{{{solar_share:.1f}}}\n")
        f.write(f"\\newcommand{{\\ValSolarSurfaceMdeux}}{{{res['solar_surface_m2']:.1f}}}\n\n")

        f.write("% --- Courant déformé mesuré ---\n")
        crest_factor = (cur['i_max'] / cur['i_rms']) if cur['i_rms'] > 0 else 0.0
        f.write(f"\\newcommand{{\\ValCourantNPoints}}{{{cur['n_points']}}}\n")
        f.write(f"\\newcommand{{\\ValCourantIrms}}{{{cur['i_rms']:.2f}}}\n")
        f.write(f"\\newcommand{{\\ValCourantImax}}{{{cur['i_max']:.2f}}}\n")
        f.write(f"\\newcommand{{\\ValCourantImin}}{{{cur['i_min']:.2f}}}\n")
        f.write(f"\\newcommand{{\\ValCourantCrestFactor}}{{{crest_factor:.2f}}}\n")


def main():
    # calculs. 
    results = compute_all_results()

    # analyse et tracé du courant

    cur_info = analyze_and_plot_current(current_file)

    # résultats en LaTeX
    generate_latex_results_file(results, cur_info)

    print(f"\n[OK] Fichier LaTeX généré : {SIM_DIR / 'results.tex'}")
    print(f"[OK] Graphique généré : {BASE_DIR / 'courant_deforme.png'}")


    #test valeurs apres relevement cos phi
    print("Qc =", results["atelier_qc"], "var")
    print("C =", results["c_atelier"] * 1e6, "µF")
    print("I avant =", results["current_tri_max"], "A")
    print("I après =", results["current_comp"], "A")

    # test z_equivalent
    print("Z_eq atelier tri =", results["z_eq_atelier"])

    #Calculs Fourier par fonction en fourier.py
    fourier = analyse_fourier(current_file)
    print(f"THD = {fourier['thd']*100:.1f} % -> apres filtrage : {fourier['thd_filtre']*100:.1f} %")
    for k, L in fourier["L_filtres"].items():
        print(f"Filtre rang {k} : C = {fourier['C_filtre']*1e6:.0f} µF; L = {L*1000:.2f} mH")

    #affiche de tableau (IA)
    print(f"\n{'Charge':24s} {'Source':16s} {'U':>5s} {'P (W)':>7s} {'Q (var)':>8s} {'S (VA)':>7s} {'cos':>5s} {'rendement':>5s} {'|I| (A)':>8s} {'déphasage':>7s} {'Z (ohm)':>18s}")
    for m in ALL_MACHINES:
        I = m.i_complex
        Z = m.z_complex
        print(f"{m.name:24s} {m.source:16s} {m.voltage:5.0f} {m.active_power_absorbed:7.0f} {m.reactive_power:8.0f} "
            f"{m.apparent_power:7.0f} {m.cos_phi:5.2f} {m.efficiency:5.2f} {abs(I):8.2f} "
            f"{np.degrees(np.angle(I)):6.1f}° {Z.real:7.1f} + j{Z.imag:6.1f}")


    # Calculs pour cables
    


    # Tableau en Excel (IA je savasi pas comment le faire)
    with open(SIM_DIR / "tableau_charges.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["Charge", "Source", "U (V)", "P (W)", "Q (var)", "S (VA)", "cos phi", "rendement",
                    "|I| (A)", "déphasage (°)", "R (ohm)", "X (ohm)", "Origine de la donnée"])
        for m in ALL_MACHINES:
            I, Z = m.i_complex, m.z_complex
            valeurs = [m.voltage, m.active_power_absorbed, m.reactive_power, m.apparent_power, m.cos_phi, m.efficiency, abs(I), np.degrees(np.angle(I)), Z.real, Z.imag]
            w.writerow([m.name, m.source] + [f"{v:.2f}".replace(".", ",") for v in valeurs])



""" TESTS FOURIER -> normalement tout est en fonction mais on sait jamais
    # Fourier pour une période 200 points
    i_vals = parse_csv(current_file)["valeurs"]
    une_periode = i_vals[ : 200]
    freqs, ampl = analyze_harmonics(une_periode, sampling_rate = 10000) #10 000 => 0,1ms
    for k in range(0,20):
        print(f"rang {k:2d} {freqs[k]:6.0f} Hz {ampl[k]:6.2f} A")
    
    #Calcul de THD = taux de distortion harmonique ; a quel point ca diverge du sinus qu'on caonnais tous
    thd = np.sqrt(np.sum(ampl[2:]**2))/ ampl[1]
    print(f"THD = {thd*100:.1f} %")

    #On a THD assez haut +-43% on av donc filter/enlever les valeurs qui contribuent beacoup au changement
    #filtrage des signaux harmoniques (rang 5 et 7 car plus grande contribution)
    ampl_filtre = ampl.copy()
    ampl_filtre[5] = 0
    ampl_filtre[7] = 0
    thd_filtre = np.sqrt(np.sum(ampl_filtre[2:]**2))/ ampl_filtre[1]
    print(f"THD apres filtrage = {thd_filtre*100: .1f} %")

    #filtre de bobine + condensateur
    #On choisit un Condensateur (ici 100µF) pour calculer le L correspondant
    print(f"L filtre rang 5 = {L_filtre(250 , 100e-6) * 1000: .2f} mH")
    print(f"L filtre rang 7 = {L_filtre(350 , 100e-6) * 1000: .2f} mH")
"""


#    for m in ALL_MACHINES:
#        print(f"{m.name:25s} R = {m.resistance:7.1f} Ω   X = {m.reactance:7.1f} Ω   L = {m.inductance*1000:6.1f} mH")

if __name__ == "__main__":
    main()