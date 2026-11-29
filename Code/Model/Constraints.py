import re
import os

from pyomo.environ import Constraint


##############################################################################################################################################################
###################################################################### LP FORMULATION ########################################################################
##############################################################################################################################################################

#%%
# --- Greenfield LP ---

class Constraints_Greenfield(): #LP
    current_directory = os.path.dirname(os.path.abspath(__file__))
    inputs_directory = os.path.join(current_directory, '..', 'Inputs')
    data_file_path = os.path.join(inputs_directory, 'Parameters.dat')
    Data_import = open(data_file_path).readlines()
    for i in range(len(Data_import)):
        if "param: Fuel_Specific_Cost_Calculation" in Data_import[i]:      
            Fuel_Specific_Cost_Calculation = int((re.findall('\d+',Data_import[i])[0]))
        
    "Objective function"
    def Net_Present_Cost_Obj(model): 
        return (sum(model.Scenario_Net_Present_Cost[s]*model.Scenario_Weight[s] for s in model.scenarios))
    
    def CO2_emission_Obj(model):
        return (sum(model.Scenario_CO2_emission[s]*model.Scenario_Weight[s] for s in model.scenarios))
    
    def Total_Variable_Cost_Obj(model):
        return (sum(model.Total_Scenario_Variable_Cost_NonAct[s]*model.Scenario_Weight[s] for s in model.scenarios))
    
    "Net Present Cost"
    def Net_Present_Cost(model):   
        return model.Net_Present_Cost == (sum(model.Scenario_Net_Present_Cost[s]*model.Scenario_Weight[s] for s in model.scenarios))
    
    # def Scenario_Net_Present_Cost(model,s): 
    #     foo = []
    #     for g in range(1,model.Generator_Types+1):
    #             foo.append((s,g))            
    #     Fuel_Cost = sum(model.Total_Fuel_Cost_Act[s,g] for s,g in foo)    
    #     return model.Scenario_Net_Present_Cost[s] == (model.Investment_Cost + model.Operation_Maintenance_Cost_Act + model.Battery_Replacement_Cost_Act[s] 
    #             + model.Scenario_Lost_Load_Cost_Act[s] + Fuel_Cost - model.Salvage_Value)  
    
    def Total_Variable_Cost(model):
        return model.Total_Variable_Cost == (sum(model.Total_Scenario_Variable_Cost_NonAct[s]*model.Scenario_Weight[s] for s in model.scenarios))
    
    def Scenario_Net_Present_Cost(model,s): 
        return model.Scenario_Net_Present_Cost[s] == (model.Investment_Cost + model.Total_Scenario_Variable_Cost_Act[s] - model.Salvage_Value)   
    
    def CO2_emission(model):
        return model.CO2_emission == (sum(model.Scenario_CO2_emission[s]*model.Scenario_Weight[s] for s in model.scenarios))
    
    def Scenario_CO2_emission(model,s): #not considering CO2 emissions from SOFC
        if model.Grid_Connection == 1:
            if model.Model_Components == 0:
                return model.Scenario_CO2_emission[s] ==  (model.RES_emission + model.GEN_emission + model.BESS_emission + model.Scenario_FUEL_emission[s] + model.Scenario_GRID_emission[s])
            if model.Model_Components == 1:
                return model.Scenario_CO2_emission[s] ==  (model.RES_emission + model.BESS_emission + model.Scenario_GRID_emission[s])
            if model.Model_Components == 2:
                return model.Scenario_CO2_emission[s] ==  (model.RES_emission + model.GEN_emission + model.Scenario_FUEL_emission[s] + model.Scenario_GRID_emission[s])
        else:
            if model.Model_Components == 0:
                return model.Scenario_CO2_emission[s] ==  (model.RES_emission + model.GEN_emission + model.BESS_emission + model.Scenario_FUEL_emission[s])
            if model.Model_Components == 1:
                return model.Scenario_CO2_emission[s] ==  (model.RES_emission + model.BESS_emission)
            if model.Model_Components == 2:
                return model.Scenario_CO2_emission[s] ==  (model.RES_emission + model.GEN_emission + model.Scenario_FUEL_emission[s])

        
    "Investment cost"
    def Investment_Cost(model):  
        upgrade_years_list = [1 for i in range(len(model.steps))]
        s_dur = model.Step_Duration 
        for i in range(1, len(model.steps)): 
            upgrade_years_list[i] = upgrade_years_list[i-1] + s_dur  
        yu_tuples_list = [[] for i in model.years]  
        for y in model.years:      
            for i in range(len(upgrade_years_list)-1):
                if y >= upgrade_years_list[i] and y < upgrade_years_list[i+1]:
                    yu_tuples_list[y-1] = (y, model.steps[i+1])          
                elif y >= upgrade_years_list[-1]:
                    yu_tuples_list[y-1] = (y, len(model.steps))            
        tup_list = [[] for i in range(len(model.steps)-1)]  
        for i in range(0, len(model.steps) - 1):
            tup_list[i] = yu_tuples_list[model.Step_Duration*i + model.Step_Duration]      
      
        Inv_Ren = sum((model.RES_Units[1,r]*model.RES_Nominal_Capacity[r]*model.RES_Specific_Investment_Cost[r])
                        + sum((((model.RES_Units[ut,r] - model.RES_Units[ut-1,r])*model.RES_Nominal_Capacity[r]*model.RES_Specific_Investment_Cost[r]))/((1+model.Discount_Rate)**(yt-1))
                        for (yt,ut) in tup_list) for r in model.renewable_sources)  
        Inv_Gen = sum((model.Generator_Nominal_Capacity[1,g]*model.Generator_Specific_Investment_Cost[g])
                        + sum((((model.Generator_Nominal_Capacity[ut,g] - model.Generator_Nominal_Capacity[ut-1,g])*model.Generator_Specific_Investment_Cost[g]))/((1+model.Discount_Rate)**(yt-1))
                        for (yt,ut) in tup_list) for g in model.generator_types)  
        Inv_Bat = ((model.Battery_Nominal_Capacity[1]*model.Battery_Specific_Investment_Cost)
                        + sum((((model.Battery_Nominal_Capacity[ut] - model.Battery_Nominal_Capacity[ut-1])*model.Battery_Specific_Investment_Cost))/((1+model.Discount_Rate)**(yt-1))
                        for (yt,ut) in tup_list)) 
        # Fuel cell: investment cost like the other components. Fuel_Cell_Connection added in here as well, when 0 without a fuel cell not counted
        Inv_FC = model.Fuel_Cell_Connection * sum((model.Fuel_Cell_Nominal_Capacity[1,fc]*model.Fuel_Cell_Specific_Investment_Cost[fc])
                + sum((((model.Fuel_Cell_Nominal_Capacity[ut,fc] - model.Fuel_Cell_Nominal_Capacity[ut-1,fc])
                        * model.Fuel_Cell_Specific_Investment_Cost[fc]))/((1+model.Discount_Rate)**(yt-1))
                    for (yt,ut) in tup_list) for fc in model.fuel_cell_types)

        Inv_Grid = 0
        for y in model.years:
            if y >= model.Year_Grid_Connection:
                Inv_Grid += (model.Grid_Connection_Cost * model.Grid_Distance)/((1+model.Discount_Rate)**(y-1)) 
        
        if model.Model_Components == 0:
            investment_cost = Inv_Ren + Inv_Gen + Inv_Bat + Inv_FC
            if model.Grid_Connection: investment_cost += Inv_Grid
            return model.Investment_Cost == investment_cost 
        if model.Model_Components == 1:
            investment_cost = Inv_Ren + Inv_Bat + Inv_FC
            if model.Grid_Connection: investment_cost += Inv_Grid
            return model.Investment_Cost == investment_cost      
        if model.Model_Components == 2:
            investment_cost = Inv_Ren + Inv_Gen + Inv_FC
            if model.Grid_Connection: investment_cost += Inv_Grid
            return model.Investment_Cost == investment_cost 
            
    
    def Investment_Cost_Limit(model):
        return model.Investment_Cost <= model.Investment_Cost_Limit
       
    "Fixed O&M costs"
    def Operation_Maintenance_Cost_Act(model):
        OyM_Ren = sum(sum((model.RES_Units[ut,r]*model.RES_Nominal_Capacity[r]*model.RES_Specific_Investment_Cost[r]*model.RES_Specific_OM_Cost[r])/((
                        1+model.Discount_Rate)**yt)for (yt,ut) in model.years_steps)for r in model.renewable_sources)    
        OyM_Gen = sum(sum((model.Generator_Nominal_Capacity[ut,g]*model.Generator_Specific_Investment_Cost[g]*model.Generator_Specific_OM_Cost[g])/((
                        1+model.Discount_Rate)**yt)for (yt,ut) in model.years_steps)for g in model.generator_types)
        OyM_Bat = sum((model.Battery_Nominal_Capacity[ut]*model.Battery_Specific_Investment_Cost*model.Battery_Specific_OM_Cost)/((
                        1+model.Discount_Rate)**yt)for (yt,ut) in model.years_steps)
        # Fuel cell: yearly O&M = installed capacity x investment cost x O&M fraction, like the genset
        OyM_FC = model.Fuel_Cell_Connection * sum(sum((model.Fuel_Cell_Nominal_Capacity[ut,fc]*model.Fuel_Cell_Specific_Investment_Cost[fc]*model.Fuel_Cell_Specific_OM_Cost[fc])/((
                    1+model.Discount_Rate)**yt) for (yt,ut) in model.years_steps) for fc in model.fuel_cell_types)
        OyM_Grid = 0
        for y in model.years:
            if y >= model.Year_Grid_Connection:
                OyM_Grid += (model.Grid_Connection_Cost * model.Grid_Distance * model.Grid_Maintenance_Cost)/((1+model.Discount_Rate)**(y)) 
        
        if model.Model_Components == 0:
            cost = OyM_Ren + OyM_Gen + OyM_Bat + OyM_FC
            if model.Grid_Connection: cost += OyM_Grid
            return model.Operation_Maintenance_Cost_Act == cost
        if model.Model_Components == 1:
            cost = OyM_Ren + OyM_Bat + OyM_FC
            if model.Grid_Connection: cost += OyM_Grid
            return model.Operation_Maintenance_Cost_Act == cost
        if model.Model_Components == 2:
            cost = OyM_Ren + OyM_Gen + OyM_FC
            if model.Grid_Connection: cost += OyM_Grid
            return model.Operation_Maintenance_Cost_Act == cost 
    
    def Operation_Maintenance_Cost_NonAct(model):
        OyM_Ren = sum(sum((model.RES_Units[ut,r]*model.RES_Nominal_Capacity[r]*model.RES_Specific_Investment_Cost[r]*model.RES_Specific_OM_Cost[r])
                        for (yt,ut) in model.years_steps)for r in model.renewable_sources)    
        OyM_Gen = sum(sum((model.Generator_Nominal_Capacity[ut,g]*model.Generator_Specific_Investment_Cost[g]*model.Generator_Specific_OM_Cost[g])
                        for (yt,ut) in model.years_steps)for g in model.generator_types)
        OyM_Bat = sum((model.Battery_Nominal_Capacity[ut]*model.Battery_Specific_Investment_Cost*model.Battery_Specific_OM_Cost)
                        for (yt,ut) in model.years_steps)
        # Fuel cell: yearly O&M = installed capacity x investment cost x O&M fraction, like the genset
        OyM_FC = model.Fuel_Cell_Connection * sum(sum(model.Fuel_Cell_Nominal_Capacity[ut,fc]*model.Fuel_Cell_Specific_Investment_Cost[fc]*model.Fuel_Cell_Specific_OM_Cost[fc]
                    for (yt,ut) in model.years_steps) for fc in model.fuel_cell_types)
        OyM_Grid = 0
        for y in model.years:
            if y >= model.Year_Grid_Connection:
                OyM_Grid += (model.Grid_Connection_Cost * model.Grid_Distance * model.Grid_Maintenance_Cost)
        
        
        if model.Model_Components == 0:
            cost = OyM_Ren + OyM_Gen + OyM_Bat + OyM_FC
            if model.Grid_Connection: cost += OyM_Grid
            return model.Operation_Maintenance_Cost_NonAct == cost 
        if model.Model_Components == 1:
            cost = OyM_Ren + OyM_Bat + OyM_FC
            if model.Grid_Connection: cost += OyM_Grid
            return model.Operation_Maintenance_Cost_NonAct == cost 
        if model.Model_Components == 2:
            cost = OyM_Ren + OyM_Gen + OyM_FC
            if model.Grid_Connection: cost += OyM_Grid
            return model.Operation_Maintenance_Cost_NonAct == cost  
    
    "Variable costs"
    def Total_Variable_Cost_Act(model):
        return model.Total_Variable_Cost_Act == (sum(model.Total_Scenario_Variable_Cost_Act[s]*model.Scenario_Weight[s] for s in model.scenarios))
    
    def Scenario_Variable_Cost_Act(model, s):
        foo = []
        for g in range(1,model.Generator_Types+1):
                foo.append((s,g))   
        Fuel_Cost = sum(model.Total_Fuel_Cost_Act[s,g] for s,g in foo)   
        # Fuel cell: biogas cost; added below to the variable cost together with the stack replacement cost (FC_Replacement_Cost)
        Fuel_Cell_Fuel_Cost = model.Fuel_Cell_Connection * sum(model.Fuel_Cell_Total_Fuel_Cost_Act[s,fc] for fc in model.fuel_cell_types)
        if model.Grid_Connection == 1:
            Electricity_Cost = model.Total_Electricity_Cost_Act[s] 
            if model.Grid_Connection_Type == 0:
                Electricity_Revenues = model.Total_Revenues_Act[s]
            else: Electricity_Revenues = 0
        else:
            Electricity_Cost = 0
            Electricity_Revenues = 0
            
        
        if model.Model_Components == 0:
            return model.Total_Scenario_Variable_Cost_Act[s] == model.Operation_Maintenance_Cost_Act + model.Battery_Replacement_Cost_Act[s] + model.Fuel_Cell_Connection*model.FC_Replacement_Cost_Act + model.Scenario_Lost_Load_Cost_Act[s] + Fuel_Cost + Fuel_Cell_Fuel_Cost + Electricity_Cost - Electricity_Revenues
        if model.Model_Components == 1:
            return model.Total_Scenario_Variable_Cost_Act[s] == model.Operation_Maintenance_Cost_Act + model.Battery_Replacement_Cost_Act[s] + model.Fuel_Cell_Connection*model.FC_Replacement_Cost_Act + model.Scenario_Lost_Load_Cost_Act[s] + Fuel_Cell_Fuel_Cost + Electricity_Cost - Electricity_Revenues
        if model.Model_Components == 2:
            return model.Total_Scenario_Variable_Cost_Act[s] == model.Operation_Maintenance_Cost_Act + model.Fuel_Cell_Connection*model.FC_Replacement_Cost_Act + model.Scenario_Lost_Load_Cost_Act[s] + Fuel_Cost + Fuel_Cell_Fuel_Cost + Electricity_Cost - Electricity_Revenues
    
    def Scenario_Variable_Cost_NonAct(model, s): 
        foo = []
        for g in range(1,model.Generator_Types+1):
            foo.append((s,g))   
        Fuel_Cost = sum(model.Total_Fuel_Cost_NonAct[s,g] for s,g in foo)  
        # Fuel cell: biogas cost; added below to the variable cost together with the stack replacement cost (FC_Replacement_Cost)
        Fuel_Cell_Fuel_Cost = model.Fuel_Cell_Connection * sum(model.Fuel_Cell_Total_Fuel_Cost_NonAct[s,fc] for fc in model.fuel_cell_types)
        if model.Grid_Connection == 1:
            Electricity_Cost = model.Total_Electricity_Cost_NonAct[s] 
            if model.Grid_Connection_Type == 0:
                Electricity_Revenues = model.Total_Revenues_NonAct[s]
            else: Electricity_Revenues = 0
        else:
            Electricity_Cost = 0
            Electricity_Revenues = 0
        
        if model.Model_Components == 0:
            return model.Total_Scenario_Variable_Cost_NonAct[s] == model.Operation_Maintenance_Cost_NonAct + model.Battery_Replacement_Cost_NonAct[s] + model.Fuel_Cell_Connection*model.FC_Replacement_Cost_NonAct + model.Scenario_Lost_Load_Cost_NonAct[s] + Fuel_Cost + Fuel_Cell_Fuel_Cost + Electricity_Cost - Electricity_Revenues
        if model.Model_Components == 1:
            return model.Total_Scenario_Variable_Cost_NonAct[s] == model.Operation_Maintenance_Cost_NonAct + model.Battery_Replacement_Cost_NonAct[s] + model.Fuel_Cell_Connection*model.FC_Replacement_Cost_NonAct + model.Scenario_Lost_Load_Cost_NonAct[s] + Fuel_Cell_Fuel_Cost + Electricity_Cost - Electricity_Revenues
        if model.Model_Components == 2:
            return model.Total_Scenario_Variable_Cost_NonAct[s] == model.Operation_Maintenance_Cost_NonAct + model.Fuel_Cell_Connection*model.FC_Replacement_Cost_NonAct + model.Scenario_Lost_Load_Cost_NonAct[s] + Fuel_Cost + Fuel_Cell_Fuel_Cost + Electricity_Cost - Electricity_Revenues
    
    def Scenario_Lost_Load_Cost_Act(model,s):    
        Cost_Lost_Load = 0         
        for y in range(1, model.Years +1):
            Num = sum(model.Lost_Load[s,y,t]*model.Lost_Load_Specific_Cost for t in model.periods)
            Cost_Lost_Load += Num/((1+model.Discount_Rate)**y)
        return  model.Scenario_Lost_Load_Cost_Act[s] == Cost_Lost_Load
    
    def Scenario_Lost_Load_Cost_NonAct(model,s):
        Cost_Lost_Load = 0         
        for y in range(1, model.Years +1):
            Num = sum(model.Lost_Load[s,y,t]*model.Lost_Load_Specific_Cost for t in model.periods)
            Cost_Lost_Load += Num
        return  model.Scenario_Lost_Load_Cost_NonAct[s] == Cost_Lost_Load
    
    if Fuel_Specific_Cost_Calculation == 0:
        def Total_Fuel_Cost_Act(model,s,g):
            Fuel_Cost_Tot = 0
            for y in range(1, model.Years +1):
                Num = sum(model.Generator_Energy_Production[s,y,g,t]*model.Generator_Marginal_Cost_1[g] for t in model.periods)
                Fuel_Cost_Tot += Num/((1+model.Discount_Rate)**y)
            return model.Total_Fuel_Cost_Act[s,g] == Fuel_Cost_Tot
        
        def Total_Fuel_Cost_NonAct(model,s,g):
            Fuel_Cost_Tot = 0
            for y in range(1, model.Years +1):
                Num = sum(model.Generator_Energy_Production[s,y,g,t]*model.Generator_Marginal_Cost_1[g] for t in model.periods)
                Fuel_Cost_Tot += Num
            return model.Total_Fuel_Cost_NonAct[s,g] == Fuel_Cost_Tot
    else:
        def Total_Fuel_Cost_Act(model,s,g):
            Fuel_Cost_Tot = 0
            for y in range(1, model.Years +1):
                Num = sum(model.Generator_Energy_Production[s,y,g,t]*model.Generator_Marginal_Cost[g,y] for t in model.periods)
                Fuel_Cost_Tot += Num/((1+model.Discount_Rate)**y)
            return model.Total_Fuel_Cost_Act[s,g] == Fuel_Cost_Tot
        
        def Total_Fuel_Cost_NonAct(model,s,g):
            Fuel_Cost_Tot = 0
            for y in range(1, model.Years +1):
                Num = sum(model.Generator_Energy_Production[s,y,g,t]*model.Generator_Marginal_Cost[g,y] for t in model.periods)
                Fuel_Cost_Tot += Num
            return model.Total_Fuel_Cost_NonAct[s,g] == Fuel_Cost_Tot

    
    # Fuel cell: discounted biogas cost = energy / (LHV x efficiency) x biogas price, the price rising each year by the cost rate
    def Total_Fuel_Cell_Fuel_Cost_Act(model,s,fc):
        Fuel_Cost_Tot = 0
        for y in range(1, model.Years + 1):
            # Fuel_Cell_Fuel_Specific_Start_Cost and Fuel_Cell_Fuel_LHV are both per m3 of raw biogas, so the
            # volumes below are m3 biogas and the biogas price is used directly.
            fuel_price = (model.Fuel_Cell_Fuel_Specific_Start_Cost[fc]
                          * ((1 + model.Fuel_Cell_Fuel_Specific_Cost_Rate[fc])**(y-1)))
            Num = sum(model.Fuel_Cell_Energy_Production[s,y,fc,t] * fuel_price /
                      (model.Fuel_Cell_Fuel_LHV[fc] * model.Fuel_Cell_Efficiency[fc]) for t in model.periods)
            Fuel_Cost_Tot += Num / ((1 + model.Discount_Rate)**y)
        return model.Fuel_Cell_Total_Fuel_Cost_Act[s,fc] == Fuel_Cost_Tot

    # Fuel cell: same biogas cost, not discounted
    def Total_Fuel_Cell_Fuel_Cost_NonAct(model,s,fc):
        Fuel_Cost_Tot = 0
        for y in range(1, model.Years + 1):
            # Fuel_Cell_Fuel_Specific_Start_Cost and Fuel_Cell_Fuel_LHV are both per m3 of raw biogas, so the
            # volumes below are m3 biogas and the biogas price is used directly.
            fuel_price = (model.Fuel_Cell_Fuel_Specific_Start_Cost[fc]
                          * ((1 + model.Fuel_Cell_Fuel_Specific_Cost_Rate[fc])**(y-1)))
            Num = sum(model.Fuel_Cell_Energy_Production[s,y,fc,t] * fuel_price /
                      (model.Fuel_Cell_Fuel_LHV[fc] * model.Fuel_Cell_Efficiency[fc]) for t in model.periods)
            Fuel_Cost_Tot += Num
        return model.Fuel_Cell_Total_Fuel_Cost_NonAct[s,fc] == Fuel_Cost_Tot

    def Total_Electricity_Cost_Act(model,s): 
        Electricity_Cost_Tot = 0
        for y in range(1, model.Years +1):
            if y >= model.Year_Grid_Connection:
                Num = sum(model.Energy_From_Grid[s,y,t]*model.Grid_Availability[s,y,t]*model.Grid_Purchased_El_Price/1000  for t in model.periods)
                Electricity_Cost_Tot += Num/((1+model.Discount_Rate)**y)
        return model.Total_Electricity_Cost_Act[s] == Electricity_Cost_Tot
       
    def Total_Electricity_Cost_NonAct(model,s): 
        Electricity_Cost_Tot = 0
        for y in range(1, model.Years +1):
            if y >= model.Year_Grid_Connection:
                Electricity_Cost_Tot += sum(model.Energy_From_Grid[s,y,t]*model.Grid_Availability[s,y,t]*model.Grid_Purchased_El_Price/1000  for t in model.periods)
        return model.Total_Electricity_Cost_NonAct[s] == Electricity_Cost_Tot
    
    
    def Total_Revenues_NonAct(model, s): 
        Revenues_Yearly = [0 for _ in model.years]
        for y in range(1, model.Years + 1):
            if y >= model.Year_Grid_Connection:
                Revenues_Yearly[y - 1] = sum(model.Energy_To_Grid[s, y, t] * model.Grid_Availability[s, y, t] * model.Grid_Sold_El_Price / 1000 for t in model.periods)
        return model.Total_Revenues_NonAct[s] == sum(Revenues_Yearly[y - 1] for y in model.years)

    def Total_Revenues_Act(model, s): 
        Revenues_Yearly = [0 for _ in model.years]
        for y in range(1, model.Years + 1):
            if y >= model.Year_Grid_Connection:
                Revenues_Yearly[y - 1] = sum(model.Energy_To_Grid[s, y, t] * model.Grid_Availability[s, y, t] * model.Grid_Sold_El_Price / 1000 for t in model.periods)
        return model.Total_Revenues_Act[s] == sum(Revenues_Yearly[y - 1] / ((1 + model.Discount_Rate) ** y) for y in model.years)
    
    def Battery_Replacement_Cost_Act(model,s):
        Battery_cost_in = [0 for y in model.years]
        Battery_cost_out = [0 for y in model.years]
        Battery_Yearly_cost = [0 for y in model.years]    
        for y in range(1,model.Years+1):    
            Battery_cost_in[y-1] = sum(model.Battery_Inflow[s,y,t]*model.Unitary_Battery_Replacement_Cost for t in model.periods)
            Battery_cost_out[y-1] = sum(model.Battery_Outflow[s,y,t]*model.Unitary_Battery_Replacement_Cost for t in model.periods)
            Battery_Yearly_cost[y-1] = Battery_cost_out[y-1] + Battery_cost_in[y-1]
        return model.Battery_Replacement_Cost_Act[s] == sum(Battery_Yearly_cost[y-1]/((1+model.Discount_Rate)**y) for y in model.years) 
        
    def Battery_Replacement_Cost_NonAct(model,s):
        Battery_cost_in = [0 for y in model.years]
        Battery_cost_out = [0 for y in model.years]
        Battery_Yearly_cost = [0 for y in model.years]    
        for y in range(1,model.Years+1):    
            Battery_cost_in[y-1] = sum(model.Battery_Inflow[s,y,t]*model.Unitary_Battery_Replacement_Cost for t in model.periods)
            Battery_cost_out[y-1] = sum(model.Battery_Outflow[s,y,t]*model.Unitary_Battery_Replacement_Cost for t in model.periods)
            Battery_Yearly_cost[y-1] = Battery_cost_out[y-1] + Battery_cost_in[y-1]
        return model.Battery_Replacement_Cost_NonAct[s] == sum(Battery_Yearly_cost[y-1] for y in model.years)
    
    # Fuel cell: stack replacement: a new stack every Fuel_Cell_Stack_Lifetime years, costing a fraction of the investment cost (discounted)
    def FC_Replacement_Cost_Act(model):
        # A new stack is bought at the end of every Fuel_Cell_Stack_Lifetime years. Example: lifetime 8,
        # project 20 years: a new stack in year 8 and in year 16. The first stack is part of the investment
        # cost, and no stack is bought in the last year, as it would not be used any more.
        FC_Yearly_cost = [0 for y in model.years]                                            # Stack cost per project year [USD], 0 to start with. 
        for fc in model.fuel_cell_types:
            for (y,ut) in model.years_steps:                                                 # y = project year, ut = investment step active in that year
                if y % model.Fuel_Cell_Stack_Lifetime[fc] == 0 and y < model.Years:          # y is exactly a multiple of the stack lifetime (8, 16, ...) and not the last year: a new stack in year y
                    FC_Yearly_cost[y-1] += (model.Fuel_Cell_Nominal_Capacity[ut,fc]          # Add to year y (position y-1): SOFC capacity in year y [W] * SOFC specific investment cost [USD/W] * fraction of the investment cost that is the stack [-]
                                            *model.Fuel_Cell_Specific_Investment_Cost[fc]    
                                            *model.Fuel_Cell_Stack_Replacement_Fraction[fc]) 
        return model.FC_Replacement_Cost_Act == sum(FC_Yearly_cost[y-1]/((1+model.Discount_Rate)**y) for y in model.years) # Sum over all years, the cost of year y discounted to today by (1+r)^y [USD]

    # Fuel cell: same stack replacement cost, not discounted
    def FC_Replacement_Cost_NonAct(model):
        # Same stack costs per year as FC_Replacement_Cost_Act, but not discounted.
        FC_Yearly_cost = [0 for y in model.years]                                            # Stack cost per project year [USD], 0 to start with.
        for fc in model.fuel_cell_types:
            for (y,ut) in model.years_steps:
                if y % model.Fuel_Cell_Stack_Lifetime[fc] == 0 and y < model.Years:          # y is exactly a multiple of the stack lifetime (8, 16, ...) and not the last year: a new stack in year y
                    FC_Yearly_cost[y-1] += (model.Fuel_Cell_Nominal_Capacity[ut,fc]          # Add to year y (position y-1): SOFC capacity in year y [W] * SOFC specific investment cost [USD/W] * fraction of the investment cost that is the stack [-]
                                            *model.Fuel_Cell_Specific_Investment_Cost[fc]
                                            *model.Fuel_Cell_Stack_Replacement_Fraction[fc])
        return model.FC_Replacement_Cost_NonAct == sum(FC_Yearly_cost[y-1] for y in model.years) # Sum over all years, not discounted [USD]

    "Salvage Value"
    def Salvage_Value(model):   
        upgrade_years_list = [1 for i in range(len(model.steps))]
        s_dur = model.Step_Duration
        for i in range(1, len(model.steps)): 
            upgrade_years_list[i] = upgrade_years_list[i-1] + s_dur
        yu_tuples_list = [[] for i in model.years]
        for y in model.years:    
            for i in range(len(upgrade_years_list)-1):
                if y >= upgrade_years_list[i] and y < upgrade_years_list[i+1]:
                    yu_tuples_list[y-1] = (y, model.steps[i+1])        
                elif y >= upgrade_years_list[-1]:
                    yu_tuples_list[y-1] = (y, len(model.steps))          
        tup_list = [[] for i in range(len(model.steps)-1)]
        for i in range(0, len(model.steps) - 1):
            tup_list[i] = yu_tuples_list[s_dur*i + s_dur]
    
        if model.Steps_Number == 1:    
            SV_Ren_1 = sum(model.RES_Units[1,r]*model.RES_Nominal_Capacity[r]*model.RES_Specific_Investment_Cost[r] * (model.RES_Lifetime[r]-model.Years)/model.RES_Lifetime[r] / 
                            ((1 + model.Discount_Rate)**(model.Years)) for r in model.renewable_sources)        
            SV_Ren_2 = 0 
            SV_Ren_3 = 0    
            SV_Gen_1 = sum(model.Generator_Nominal_Capacity[1,g]*model.Generator_Specific_Investment_Cost[g] * (model.Generator_Lifetime[g]-model.Years)/model.Generator_Lifetime[g] / 
                            ((1 + model.Discount_Rate)**(model.Years)) for g in model.generator_types)        
            SV_Gen_2 = 0
            SV_Gen_3 = 0
            # Fuel cell: salvage value of the fuel cell without its stack, same rule as the genset (SV_FC_1/2/3 per investment step)
            SV_FC_1 = sum(model.Fuel_Cell_Nominal_Capacity[1,fc]*model.Fuel_Cell_Specific_Investment_Cost[fc]*(1-model.Fuel_Cell_Stack_Replacement_Fraction[fc]) * (model.Fuel_Cell_Lifetime[fc]-model.Years)/model.Fuel_Cell_Lifetime[fc] /   # Without the stack fraction: the stack does not last Fuel_Cell_Lifetime, see SV_FC_Stack
                            ((1 + model.Discount_Rate)**(model.Years)) for fc in model.fuel_cell_types)
            SV_FC_2 = 0
            SV_FC_3 = 0
            SV_Grid = model.Grid_Distance*model.Grid_Connection_Cost*model.Grid_Connection / ((1 + model.Discount_Rate)**(model.Years - model.Year_Grid_Connection))
          
        if model.Steps_Number == 2:    
            yt_last_up = upgrade_years_list[1]       
            SV_Ren_1 = sum(model.RES_Units[1,r]*model.RES_Nominal_Capacity[r]*model.RES_Specific_Investment_Cost[r] * (model.RES_Lifetime[r]-model.Years)/model.RES_Lifetime[r] / 
                            ((1 + model.Discount_Rate)**(model.Years)) for r in model.renewable_sources)        
            SV_Ren_2 = sum((model.RES_Units[2,r]-model.RES_Units[1,r])*model.RES_Nominal_Capacity[r]*model.RES_Specific_Investment_Cost[r] * (model.RES_Lifetime[r]+(yt_last_up-1)-model.Years)/model.RES_Lifetime[r] / 
                            ((1 + model.Discount_Rate)**(model.Years)) for r in model.renewable_sources)        
            SV_Ren_3 = 0    
            SV_Gen_1 = sum(model.Generator_Nominal_Capacity[1,g]*model.Generator_Specific_Investment_Cost[g] * (model.Generator_Lifetime[g]-model.Years)/model.Generator_Lifetime[g] / 
                            ((1 + model.Discount_Rate)**(model.Years)) for g in model.generator_types)        
            SV_Gen_2 = sum((model.Generator_Nominal_Capacity[2,g]-model.Generator_Nominal_Capacity[1,g])*model.Generator_Specific_Investment_Cost[g] * (model.Generator_Lifetime[g]+(yt_last_up-1)-model.Years)/model.Generator_Lifetime[g] / 
                            ((1 + model.Discount_Rate)**(model.Years)) for g in model.generator_types)
            SV_Gen_3 = 0
            # Fuel cell: salvage value of the fuel cell without its stack, same rule as the genset (SV_FC_1/2/3 per investment step)
            SV_FC_1 = sum(model.Fuel_Cell_Nominal_Capacity[1,fc]*model.Fuel_Cell_Specific_Investment_Cost[fc]*(1-model.Fuel_Cell_Stack_Replacement_Fraction[fc]) * (model.Fuel_Cell_Lifetime[fc]-model.Years)/model.Fuel_Cell_Lifetime[fc] /   # Without the stack fraction: the stack does not last Fuel_Cell_Lifetime, see SV_FC_Stack
                            ((1 + model.Discount_Rate)**(model.Years)) for fc in model.fuel_cell_types)
            SV_FC_2 = sum((model.Fuel_Cell_Nominal_Capacity[2,fc]-model.Fuel_Cell_Nominal_Capacity[1,fc])*model.Fuel_Cell_Specific_Investment_Cost[fc]*(1-model.Fuel_Cell_Stack_Replacement_Fraction[fc]) * (model.Fuel_Cell_Lifetime[fc]+(yt_last_up-1)-model.Years)/model.Fuel_Cell_Lifetime[fc] /   # Without the stack fraction: the stack does not last Fuel_Cell_Lifetime, see SV_FC_Stack
                            ((1 + model.Discount_Rate)**(model.Years)) for fc in model.fuel_cell_types)
            SV_FC_3 = 0
            SV_Grid = model.Grid_Distance*model.Grid_Connection_Cost*model.Grid_Connection / ((1 + model.Discount_Rate)**(model.Years - model.Year_Grid_Connection)) 
        if model.Steps_Number > 2:
            tup_list_2 = [[] for i in range(len(model.steps)-2)]
            for i in range(len(model.steps) - 2):
                tup_list_2[i] = yu_tuples_list[s_dur*i + s_dur]
            yt_last_up = upgrade_years_list[-1]
            ut_last_up = tup_list[-1][1]    
            ut_seclast_up = tup_list[-2][1]
    
            SV_Ren_1 = sum(model.RES_Units[1,r]*model.RES_Nominal_Capacity[r]*model.RES_Specific_Investment_Cost[r] * (model.RES_Lifetime[r]-model.Years)/model.RES_Lifetime[r] / 
                            ((1 + model.Discount_Rate)**(model.Years)) for r in model.renewable_sources)    
            SV_Ren_2 = sum((model.RES_Units[ut_last_up,r] - model.RES_Units[ut_seclast_up,r])*model.RES_Nominal_Capacity[r]*model.RES_Specific_Investment_Cost[r] * (model.RES_Lifetime[r]+(yt_last_up-1)-model.Years)/model.RES_Lifetime[r] / 
                            ((1 + model.Discount_Rate)**(model.Years)) for r in model.renewable_sources)
            SV_Ren_3 = sum(sum((model.RES_Units[ut,r] - model.RES_Units[ut-1,r])*model.RES_Nominal_Capacity[r]*model.RES_Specific_Investment_Cost[r] * (model.RES_Lifetime[r]+(yt-1)-model.Years)/model.RES_Lifetime[r] / 
                            ((1+model.Discount_Rate)**model.Years) for (yt,ut) in tup_list_2) for r in model.renewable_sources)        
            SV_Gen_1 = sum(model.Generator_Nominal_Capacity[1,g]*model.Generator_Specific_Investment_Cost[g] * (model.Generator_Lifetime[g]-model.Years)/model.Generator_Lifetime[g] / 
                            ((1 + model.Discount_Rate)**(model.Years)) for g in model.generator_types)
            SV_Gen_2 = sum((model.Generator_Nominal_Capacity[ut_last_up,g] - model.Generator_Nominal_Capacity[ut_seclast_up,g])*model.Generator_Specific_Investment_Cost[g] * (model.Generator_Lifetime[g]+(yt_last_up-1)-model.Years)/model.Generator_Lifetime[g] / 
                            ((1 + model.Discount_Rate)**(model.Years)) for g in model.generator_types)
            SV_Gen_3 = sum(sum((model.Generator_Nominal_Capacity[ut,g] - model.Generator_Nominal_Capacity[ut-1,g])*model.Generator_Specific_Investment_Cost[g] * (model.Generator_Lifetime[g]+(yt-1)-model.Years)/model.Generator_Lifetime[g] / 
                            ((1+model.Discount_Rate)**model.Years) for (yt,ut) in tup_list_2) for g in model.generator_types)
            # Fuel cell: salvage value of the fuel cell without its stack, same rule as the genset (SV_FC_1/2/3 per investment step)
            SV_FC_1 = sum(model.Fuel_Cell_Nominal_Capacity[1,fc]*model.Fuel_Cell_Specific_Investment_Cost[fc]*(1-model.Fuel_Cell_Stack_Replacement_Fraction[fc]) * (model.Fuel_Cell_Lifetime[fc]-model.Years)/model.Fuel_Cell_Lifetime[fc] /   # Without the stack fraction: the stack does not last Fuel_Cell_Lifetime, see SV_FC_Stack
                            ((1 + model.Discount_Rate)**(model.Years)) for fc in model.fuel_cell_types)
            SV_FC_2 = sum((model.Fuel_Cell_Nominal_Capacity[ut_last_up,fc] - model.Fuel_Cell_Nominal_Capacity[ut_seclast_up,fc])*model.Fuel_Cell_Specific_Investment_Cost[fc]*(1-model.Fuel_Cell_Stack_Replacement_Fraction[fc]) * (model.Fuel_Cell_Lifetime[fc]+(yt_last_up-1)-model.Years)/model.Fuel_Cell_Lifetime[fc] /   # Without the stack fraction: the stack does not last Fuel_Cell_Lifetime, see SV_FC_Stack
                            ((1 + model.Discount_Rate)**(model.Years)) for fc in model.fuel_cell_types)
            SV_FC_3 = sum(sum((model.Fuel_Cell_Nominal_Capacity[ut,fc] - model.Fuel_Cell_Nominal_Capacity[ut-1,fc])*model.Fuel_Cell_Specific_Investment_Cost[fc]*(1-model.Fuel_Cell_Stack_Replacement_Fraction[fc]) * (model.Fuel_Cell_Lifetime[fc]+(yt-1)-model.Years)/model.Fuel_Cell_Lifetime[fc] /   # Without the stack fraction: the stack does not last Fuel_Cell_Lifetime, see SV_FC_Stack
                            ((1+model.Discount_Rate)**model.Years) for (yt,ut) in tup_list_2) for fc in model.fuel_cell_types)
            SV_Grid = model.Grid_Distance*model.Grid_Connection_Cost*model.Grid_Connection / ((1 + model.Discount_Rate)**(model.Years - model.Year_Grid_Connection)) 
            
        # Fuel cell: salvage value of the stack in place at the end, by its unused stack life
        # The stack bought last is only partly used when the project ends; its unused part is counted as
        # salvage value, like the other components. Example: project 20 years, stack lifetime 8: the stack
        # bought in year 16 is used in years 17-20, so 4 of its 8 years are left: 4/8 of the stack cost.
        SV_FC_Stack = 0                                                                      # Salvage value of the last stack, summed over the fuel cell types; SV_FC_1/2/3 above cover the rest of the SOFC
        for fc in model.fuel_cell_types:
            Stack_Lifetime = model.Fuel_Cell_Stack_Lifetime[fc]                              # Years between stack replacements
            Last_Stack_Year = ((model.Years-1)//Stack_Lifetime)*Stack_Lifetime               # Year the last stack was bought: the last multiple of the lifetime before the final year (16 in the example), or 0 if no new stack was bought (the first stack)
            Unused_Life = (Last_Stack_Year+Stack_Lifetime-model.Years)/Stack_Lifetime        # Part of its life left at the end: it lasts until Last_Stack_Year + lifetime, the project ends at Years. Example: (16+8-20)/8 = 4/8
            SV_FC_Stack += (model.Fuel_Cell_Nominal_Capacity[len(model.steps),fc]            # SOFC capacity in the last investment step [W]
                            *model.Fuel_Cell_Specific_Investment_Cost[fc]                    #   x SOFC investment cost [USD/W]
                            *model.Fuel_Cell_Stack_Replacement_Fraction[fc]                  #   x fraction of the investment cost that is the stack [-]
                            *Unused_Life                                                     #   x unused part of its life [-]
                            /((1+model.Discount_Rate)**model.Years))                         #   discounted from the end of the project, like the other salvage values

        if model.Model_Components == 0 or model.Model_Components == 2:
            return model.Salvage_Value == SV_Ren_1 + SV_Gen_1 + SV_Ren_2 + SV_Gen_2 + SV_Ren_3 + SV_Gen_3 + SV_Grid + model.Fuel_Cell_Connection*(SV_FC_1 + SV_FC_2 + SV_FC_3 + SV_FC_Stack)
        if model.Model_Components == 1:
            return model.Salvage_Value == SV_Ren_1 + SV_Ren_2 + SV_Ren_3 + SV_Grid + model.Fuel_Cell_Connection*(SV_FC_1 + SV_FC_2 + SV_FC_3 + SV_FC_Stack)
    
    def Energy_balance(model,s,yt,ut,t): # Energy balance
        Foo = []
        for r in model.renewable_sources:
            Foo.append((s,yt,r,t))    
        Total_Renewable_Energy = sum(model.RES_Energy_Production[j] for j in Foo)    
        foo=[]
        for g in model.generator_types:
            foo.append((s,yt,g,t))    
        Total_Generator_Energy = sum(model.Generator_Energy_Production[i] for i in foo)
        # Fuel cell: its output is added as a supply in the energy balance
        foo_fc=[]
        for fc in model.fuel_cell_types:
            foo_fc.append((s,yt,fc,t))
        Total_Fuel_Cell_Energy = model.Fuel_Cell_Connection * sum(model.Fuel_Cell_Energy_Production[j] for j in foo_fc)
        if model.Grid_Connection == 1:
            En_From_Grid = model.Energy_From_Grid[s,yt,t]*model.Grid_Availability[s,yt,t]
            if model.Grid_Connection_Type == 0:
                En_To_Grid = model.Energy_To_Grid[s,yt,t]*model.Grid_Availability[s,yt,t]
            else: En_To_Grid = 0
        else:
            En_From_Grid = 0
            En_To_Grid = 0
       
        if model.Model_Components == 0:
           return model.Energy_Demand[s,yt,t] == (Total_Renewable_Energy 
                                                   + Total_Generator_Energy
                                                  + Total_Fuel_Cell_Energy
                                                   + En_From_Grid
                                                   - En_To_Grid 
                                                   + model.Battery_Outflow[s,yt,t]
                                                   - model.Battery_Inflow[s,yt,t] 
                                                   + model.Lost_Load[s,yt,t]  
                                                   - model.Energy_Curtailment[s,yt,t] )     
        if model.Model_Components == 1:
           return model.Energy_Demand[s,yt,t] == (Total_Renewable_Energy 
                                                   + Total_Fuel_Cell_Energy
                                                   + En_From_Grid
                                                   - En_To_Grid 
                                                   + model.Battery_Outflow[s,yt,t]
                                                   - model.Battery_Inflow[s,yt,t] 
                                                   + model.Lost_Load[s,yt,t]  
                                                   - model.Energy_Curtailment[s,yt,t] )     
        if model.Model_Components == 2:
           return model.Energy_Demand[s,yt,t] == (Total_Renewable_Energy 
                                                   + Total_Generator_Energy
                                                  + Total_Fuel_Cell_Energy
                                                   + En_From_Grid
                                                   - En_To_Grid 
                                                   + model.Lost_Load[s,yt,t]  
                                                   - model.Energy_Curtailment[s,yt,t] )     
    
    
    def Maximum_Energy_Curtailment(model,s,yt,ut,t):
        return model.Energy_Curtailment[s,yt,t] <= sum(
            model.RES_Energy_Production[s,yt,r,t] for r in model.renewable_sources
        )

    "Renewable Energy Sources constraints"
    def Renewable_Energy(model,s,yt,ut,r,t): # Energy output of the RES
        return model.RES_Energy_Production[s,yt,r,t] == model.RES_Unit_Energy_Production[s,r,t]*model.RES_Inverter_Efficiency[r]*model.RES_Units[ut,r]
    
    def Renewable_Energy_Penetration(model,ut):    
        upgrade_years_list = [1 for i in range(len(model.steps))]
        s_dur = model.Step_Duration
        for i in range(1, len(model.steps)): 
            upgrade_years_list[i] = upgrade_years_list[i-1] + s_dur
        yu_tuples_list = [0 for i in model.years]
        if model.Steps_Number == 1:
            for y in model.years:        
                yu_tuples_list[y-1] = (y, 1)
        else:    
            for y in model.years:        
                for i in range(len(upgrade_years_list)-1):
                    if y >= upgrade_years_list[i] and y < upgrade_years_list[i+1]:
                        yu_tuples_list[y-1] = (y, model.steps[i+1])            
                    elif y >= upgrade_years_list[-1]:
                        yu_tuples_list[y-1] = (y, len(model.steps))       
        years_list = []
        for i in yu_tuples_list:
            if i[1]==ut:
                years_list += [i[0]]            
        Foo=[]
        for s in range(1, model.Scenarios + 1):
            for y in years_list:
                for g in range(1, model.Generator_Types+1):
                    for t in range(1,model.Periods+1):
                        Foo.append((s,y,g,t))                        
        foo=[]
        for s in range(1, model.Scenarios + 1):
            for y in years_list:
                for r in range(1, model.RES_Sources+1):
                    for t in range(1,model.Periods+1):
                        foo.append((s,y,r,t)) 
        goo=[]
        for s in range(1, model.Scenarios + 1):
            for y in years_list:
                    for t in range(1,model.Periods+1):
                        goo.append((s,y,t))
        # Fuel cell: its output counts as non-renewable energy in the minimum renewable penetration, could be changed to renewable if the fuel is biogas and this variable wants to be assessed.
        ffc=[]
        for s in range(1, model.Scenarios + 1):
            for y in years_list:
                for fc in range(1, model.Fuel_Cell_Types+1):
                    for t in range(1,model.Periods+1):
                        ffc.append((s,y,fc,t))
                        
        E_gen = sum(model.Generator_Energy_Production[s,y,g,t]*model.Scenario_Weight[s]
                    for s,y,g,t in Foo)
        E_ren = sum(model.RES_Energy_Production[s,y,r,t]*model.Scenario_Weight[s]
                    for s,y,r,t in foo)
        E_fc = model.Fuel_Cell_Connection * sum(model.Fuel_Cell_Energy_Production[s,y,fc,t]*model.Scenario_Weight[s]
                    for s,y,fc,t in ffc)
        if model.Grid_Connection == 1:
            E_From_Grid = sum(model.Energy_From_Grid[s,y,t]*model.Grid_Availability[s,y,t]*model.Scenario_Weight[s]
                    for s,y,t in goo)
        else: E_From_Grid = 0
 
        return  (1 - model.Renewable_Penetration)*E_ren >= model.Renewable_Penetration*(E_gen + E_From_Grid + E_fc) 
    
    def Renewables_Min_Step_Units(model,yt,ut,r):
        if ut > 1:
            return model.RES_Units[ut,r] >= model.RES_Units[ut-1,r]
        elif ut == 1:
            return model.RES_Units[ut,r] == model.RES_Units[ut,r]
    
    "Maximum land use constraint for Renewables"
    def Renewables_Max_Land_Use(model,ut):
        return (sum((model.RES_Units[ut,r]*model.RES_Nominal_Capacity[r]*(model.RES_Specific_Area[r]/1000)) for r in model.renewable_sources)) <= model.Renewables_Total_Area
    
    "Battery Energy Storage constraints"
    def State_of_Charge(model,s,yt,ut,t): # State of Charge of the battery
        if t==1 and yt==1: # The state of charge (State_Of_Charge) for the period 0 is equal to the Battery size.
            return model.Battery_SOC[s,yt,t] == model.Battery_Nominal_Capacity[ut]*model.Battery_Initial_SOC - model.Battery_Outflow[s,yt,t]/model.Battery_Discharge_Battery_Efficiency + model.Battery_Inflow[s,yt,t]*model.Battery_Charge_Battery_Efficiency
        if t==1 and yt!=1:
            return model.Battery_SOC[s,yt,t] == model.Battery_SOC[s,yt-1,model.Periods] - model.Battery_Outflow[s,yt,t]/model.Battery_Discharge_Battery_Efficiency + model.Battery_Inflow[s,yt,t]*model.Battery_Charge_Battery_Efficiency
        else:  
            return model.Battery_SOC[s,yt,t] == model.Battery_SOC[s,yt,t-1] - model.Battery_Outflow[s,yt,t]/model.Battery_Discharge_Battery_Efficiency + model.Battery_Inflow[s,yt,t]*model.Battery_Charge_Battery_Efficiency    
    
    def Maximum_Charge(model,s,yt,ut,t): # Maximun state of charge of the Battery
        return model.Battery_SOC[s,yt,t] <= model.Battery_Nominal_Capacity[ut]
    
    def Minimum_Charge(model,s,yt,ut,t): # Minimun state of charge
        return model.Battery_SOC[s,yt,t] >= model.Battery_Nominal_Capacity[ut]*(1-model.Battery_Depth_of_Discharge)
    
    def Max_Power_Battery_Charge(model,ut): 
        return model.Battery_Maximum_Charge_Power[ut] == model.Battery_Nominal_Capacity[ut]/model.Maximum_Battery_Charge_Time
    
    def Max_Power_Battery_Discharge(model,ut):
        return model.Battery_Maximum_Discharge_Power[ut] == model.Battery_Nominal_Capacity[ut]/model.Maximum_Battery_Discharge_Time
    
    def Max_Bat_flow_in(model,s,yt,ut,t): # Minimun flow of energy for the charge fase
        return model.Battery_Inflow[s,yt,t] <= model.Battery_Maximum_Charge_Power[ut]*model.Delta_Time
    
    def Max_Bat_flow_out(model,s,yt,ut,t): # Minimun flow of energy for the discharge fase
        return model.Battery_Outflow[s,yt,t] <= model.Battery_Maximum_Discharge_Power[ut]*model.Delta_Time
    
    def Max_Bat_out(model,s,yt,ut,t):
        return model.Battery_Outflow[s,yt,t] <= model.Energy_Demand[s,yt,t]
        
    def Battery_Min_Capacity(model,ut):    
        return   model.Battery_Nominal_Capacity[ut] >= model.Battery_Min_Capacity[ut]
    
    def Battery_Min_Step_Capacity(model,yt,ut):    
        if ut > 1:
            return model.Battery_Nominal_Capacity[ut] >= model.Battery_Nominal_Capacity[ut-1]
        elif ut == 1:
            return model.Battery_Nominal_Capacity[ut] == model.Battery_Nominal_Capacity[ut]
    
    def Battery_Single_Flow_Discharge(model,s,yt,ut,t):
        return   model.Battery_Outflow[s,yt,t] <= model.Single_Flow_BESS[s,yt,t]*model.Battery_Maximum_Discharge_Power[ut]*model.Delta_Time
    
    def Battery_Single_Flow_Charge(model,s,yt,ut,t):
        return   model.Battery_Inflow[s,yt,t] <= (1-model.Single_Flow_BESS[s,yt,t])*model.Battery_Maximum_Charge_Power[ut]*model.Delta_Time

    
    "Diesel generator constraints"
    def Maximum_Generator_Energy_1(model,s,yt,ut,g,t): 
        return model.Generator_Energy_Production[s,yt,g,t] <= model.Generator_Nominal_Capacity[ut,g]*model.Delta_Time
    
    def Maximum_Generator_Energy_2(model,s,yt,ut,g,t): 
        return model.Generator_Energy_Production[s,yt,g,t] <= model.Energy_Demand[s,yt,t]*model.Delta_Time
    
    def Generator_Min_Step_Capacity(model,yt,ut,g):
        if ut > 1:
            return model.Generator_Nominal_Capacity[ut,g] >= model.Generator_Nominal_Capacity[ut-1,g]
        elif ut ==1:
            return model.Generator_Nominal_Capacity[ut,g] == model.Generator_Nominal_Capacity[ut,g]


    "Fuel cell constraints"
    # Fuel cell: output per hour <= installed capacity
    def Maximum_Fuel_Cell_Energy(model,s,yt,ut,fc,t): 
        return model.Fuel_Cell_Energy_Production[s,yt,fc,t] <= model.Fuel_Cell_Nominal_Capacity[ut,fc]*model.Delta_Time

    # Fuel cell: installed capacity cannot shrink from one investment step to the next, like the genset
    def Fuel_Cell_Min_Step_Capacity(model,yt,ut,fc):
        if ut > 1:
            return model.Fuel_Cell_Nominal_Capacity[ut,fc] >= model.Fuel_Cell_Nominal_Capacity[ut-1,fc]
        elif ut ==1:
            return model.Fuel_Cell_Nominal_Capacity[ut,fc] == model.Fuel_Cell_Nominal_Capacity[ut,fc]

    # Fuel cell: ramp-up limit: output may rise at most Ramp_Rate x installed capacity per hour
    def Fuel_Cell_Ramp_Up(model, s, yt, ut, fc, t):
        """SOFC ramp-up limit. Should always be active: Fuel_Cell_Ramp_Constraint = 0 exists
        only for validation of the model.

            E[t] - E[t-1] <= Fuel_Cell_Ramp_Rate * installed_capacity * Delta_Time

        E is the SOFC energy per time step [Wh]; with hourly time steps Fuel_Cell_Ramp_Rate is a fraction of the capacity per hour.

        The output may rise by at most Fuel_Cell_Ramp_Rate x the installed capacity per hour. The LP has
        no on/off modules, so there are no start-ups. The first hour of the project ramps up from zero,
        so the SOFC cannot be at full output in hour 1.
        """
        P = int(model.Periods())                                                             # number of hours in one year
        # Output in the previous hour (prev):
        if t == 1 and yt == 1:                                                               # first hour of the project:
            prev = 0                                                                         #   the SOFC starts from zero
        elif t == 1:                                                                         # first hour of a later year:
            prev = model.Fuel_Cell_Energy_Production[s, yt - 1, fc, P]                       #   last hour of the previous year
        else:                                                                                # any other hour:
            prev = model.Fuel_Cell_Energy_Production[s, yt, fc, t - 1]                       #   previous hour of this year
        # Ramp limit:
        return (model.Fuel_Cell_Energy_Production[s, yt, fc, t] - prev                       # rise in output from the previous hour [Wh]
                <= model.Fuel_Cell_Ramp_Rate[fc]                                             #   <= ramp rate
                * model.Fuel_Cell_Nominal_Capacity[ut, fc] * model.Delta_Time)               #   x installed capacity x time step [Wh]

    # Fuel cell: ramp-down limit: output may fall at most Ramp_Rate x installed capacity per hour
    def Fuel_Cell_Ramp_Down(model, s, yt, ut, fc, t):
        """SOFC ramp-down limit. Should always be active: Fuel_Cell_Ramp_Constraint = 0 exists
        only for validation of the model.

            E[t-1] - E[t] <= Fuel_Cell_Ramp_Rate * installed_capacity * Delta_Time

        E is the SOFC energy per time step [Wh]; with hourly time steps Fuel_Cell_Ramp_Rate is a fraction of the capacity per hour.

        The output may fall by at most Fuel_Cell_Ramp_Rate x the installed capacity per hour. The LP has
        no on/off modules, so there are no shutdowns. The first hour of the project is skipped, as there
        is no previous hour.
        """
        P = int(model.Periods())                                                             # number of hours in one year
        # Output in the previous hour (prev):
        if t == 1 and yt == 1:                                                               # first hour of the project:
            return Constraint.Skip                                                           #   no previous hour, so no constraint
        elif t == 1:                                                                         # first hour of a later year:
            prev = model.Fuel_Cell_Energy_Production[s, yt - 1, fc, P]                       #   last hour of the previous year
        else:                                                                                # any other hour:
            prev = model.Fuel_Cell_Energy_Production[s, yt, fc, t - 1]                       #   previous hour of this year
        # Ramp limit:
        return (prev - model.Fuel_Cell_Energy_Production[s, yt, fc, t]                       # fall in output from the previous hour [Wh]
                <= model.Fuel_Cell_Ramp_Rate[fc]                                             #   <= ramp rate
                * model.Fuel_Cell_Nominal_Capacity[ut, fc] * model.Delta_Time)               #   x installed capacity x time step [Wh]

    # Islanding back-up (new): during a grid outage a grid-forming source (genset, battery; off-grid also the fuel cell) covers a share of demand
    def Islanding_Generator_Backup(model, s, yt, ut, t):
        """Islanding back-up: during a grid outage, grid-forming components must supply at least a
        minimum share of the demand (only built when Islanding_Backup_Constraint == 1).

            grid_forming_supply[t] >= Islanding_Backup_Share * Demand[t]

        Hours in which there is no outage (Grid_Availability = 1) are skipped. Which components
        count as grid_forming_supply depends on Model_Components: genset output and battery discharge (0),
        battery discharge only (1) or genset output only (2).

        PV and wind are grid-following and never count: they can only supply the rest of the demand,
        next to a grid-forming source. The SOFC depends on the grid connection:
        - With a grid connection (Grid_Connection = 1) it is assumed to have a grid-following inverter that follows the grid-forming components, which have to fulfil the islanding backup share.
        - Off-grid (Grid_Connection = 0) Grid_Availability is 0 in every hour, so the islanding backup share applies in
          every hour. There the SOFC is assumed to have a grid-forming inverter and counts as grid-forming supply.
        """
        if model.Grid_Availability[s, yt, t] != 0:                                         # grid available in this hour: no islanding,
            return Constraint.Skip                                                         # no constraint applied for this hour
        Min_Islanding_Energy = model.Islanding_Backup_Share * model.Energy_Demand[s, yt, t] # energy the grid-forming sources must supply at least in this hour [Wh]
        grid_forming_sofc_supply = 0                                                       # SOFC counts only off-grid (with a grid connection it follows the grid)
        if model.Grid_Connection == 0 and model.Fuel_Cell_Connection == 1:                 # off-grid with an SOFC; without an SOFC its output variable is free, so it must not count
            grid_forming_sofc_supply = sum(model.Fuel_Cell_Energy_Production[s, yt, fc, t] for fc in model.fuel_cell_types) #   total SOFC output in this hour [Wh]
        if model.Model_Components == 1:                                                    # batteries only (no genset):
            return model.Battery_Outflow[s, yt, t] + grid_forming_sofc_supply >= Min_Islanding_Energy #   battery discharge + SOFC must cover the share
        grid_forming_gen_supply = sum(model.Generator_Energy_Production[s, yt, g, t] for g in model.generator_types) # total genset output in this hour [Wh]
        if model.Model_Components == 0:                                                    # batteries and gensets:
            return grid_forming_gen_supply + model.Battery_Outflow[s, yt, t] + grid_forming_sofc_supply >= Min_Islanding_Energy #   genset + battery discharge + SOFC must cover the share
        return grid_forming_gen_supply + grid_forming_sofc_supply >= Min_Islanding_Energy  # gensets only (Model_Components = 2): genset + SOFC must cover the share

    "Lost load constraints"
    def Maximum_Lost_Load(model,s,yt): # Maximum admittable lost load
        return model.Lost_Load_Fraction >= (sum(model.Lost_Load[s,yt,t] for t in model.periods)/sum(model.Energy_Demand[s,yt,t] for t in model.periods))
    
    "Emission constraints"
    def RES_emission(model): #LCA emissions of RES
        upgrade_years_list = [1 for i in range(len(model.steps))]
        s_dur = model.Step_Duration 
        for i in range(1, len(model.steps)): 
            upgrade_years_list[i] = upgrade_years_list[i-1] + s_dur  
        yu_tuples_list = [[] for i in model.years]  
        for y in model.years:      
            for i in range(len(upgrade_years_list)-1):
                if y >= upgrade_years_list[i] and y < upgrade_years_list[i+1]:
                    yu_tuples_list[y-1] = (y, model.steps[i+1])          
                elif y >= upgrade_years_list[-1]:
                    yu_tuples_list[y-1] = (y, len(model.steps))            
        tup_list = [[] for i in range(len(model.steps)-1)]  
        for i in range(0, len(model.steps) - 1):
            tup_list[i] = yu_tuples_list[model.Step_Duration*i + model.Step_Duration]  
            
        return model.RES_emission == sum(model.RES_unit_CO2_emission[r]*model.RES_Units[1,r]*model.RES_Nominal_Capacity[r]/1e3 for r in model.renewable_sources)+sum(sum(model.RES_unit_CO2_emission[r]*(model.RES_Units[ut,r]-model.RES_Units[ut-1,r])*model.RES_Nominal_Capacity[r]/1e3 for (yt,ut) in tup_list) for r in model.renewable_sources)
    
    def GEN_emission(model): #LCA emissions of generator
        upgrade_years_list = [1 for i in range(len(model.steps))]
        s_dur = model.Step_Duration 
        for i in range(1, len(model.steps)): 
            upgrade_years_list[i] = upgrade_years_list[i-1] + s_dur  
        yu_tuples_list = [[] for i in model.years]  
        for y in model.years:      
            for i in range(len(upgrade_years_list)-1):
                if y >= upgrade_years_list[i] and y < upgrade_years_list[i+1]:
                    yu_tuples_list[y-1] = (y, model.steps[i+1])          
                elif y >= upgrade_years_list[-1]:
                    yu_tuples_list[y-1] = (y, len(model.steps))            
        tup_list = [[] for i in range(len(model.steps)-1)]  
        for i in range(0, len(model.steps) - 1):
            tup_list[i] = yu_tuples_list[model.Step_Duration*i + model.Step_Duration]
            
        return model.GEN_emission == sum(model.Generator_Nominal_Capacity[1,g]/1e3*model.GEN_unit_CO2_emission[g] for g in model.generator_types)+sum(sum((model.Generator_Nominal_Capacity[ut,g]-model.Generator_Nominal_Capacity[ut-1,g])/1e3*model.GEN_unit_CO2_emission[g] for (yt,ut) in tup_list) for g in model.generator_types)
    
    def FUEL_emission(model,s,yt,ut,g,t): #Emissions from fuel consumption
        return model.FUEL_emission[s,yt,g,t] == model.Generator_Energy_Production[s,yt,g,t]/model.Fuel_LHV[g]/model.Generator_Efficiency[g]*model.FUEL_unit_CO2_emission[g] 
    
    def GRID_emission(model, s, y, t):
        if y >= model.Year_Grid_Connection:
            return model.GRID_emission[s,y,t] == model.Energy_From_Grid[s,y,t] * model.National_Grid_Specific_CO2_emissions/1e3
        else:
            return model.GRID_emission[s, y, t] == 0
     
    def BESS_emission(model): #LCA emissions of battery
        upgrade_years_list = [1 for i in range(len(model.steps))]
        s_dur = model.Step_Duration 
        for i in range(1, len(model.steps)): 
            upgrade_years_list[i] = upgrade_years_list[i-1] + s_dur  
        yu_tuples_list = [[] for i in model.years]  
        for y in model.years:      
            for i in range(len(upgrade_years_list)-1):
                if y >= upgrade_years_list[i] and y < upgrade_years_list[i+1]:
                    yu_tuples_list[y-1] = (y, model.steps[i+1])          
                elif y >= upgrade_years_list[-1]:
                    yu_tuples_list[y-1] = (y, len(model.steps))            
        tup_list = [[] for i in range(len(model.steps)-1)]  
        for i in range(0, len(model.steps) - 1):
            tup_list[i] = yu_tuples_list[model.Step_Duration*i + model.Step_Duration]
            
        return model.BESS_emission == model.Battery_Nominal_Capacity[1]/1e3*model.BESS_unit_CO2_emission+sum((model.Battery_Nominal_Capacity[ut]-model.Battery_Nominal_Capacity[ut-1])/1e3*model.BESS_unit_CO2_emission for (yt,ut) in tup_list)
        
    def Scenario_FUEL_emission(model,s): 
        return model.Scenario_FUEL_emission[s] == sum(sum(sum(model.Generator_Energy_Production[s,y,g,t]/model.Fuel_LHV[g]/model.Generator_Efficiency[g]*model.FUEL_unit_CO2_emission[g]  for t in model.periods) for y in model.years) for g in model.generator_types) 
    
    def Scenario_GRID_emission(model, s):
        Total_Grid_Emission = 0
        for y in range(1, model.Years + 1):
            if y >= model.Year_Grid_Connection:
                Total_Grid_Emission += sum(model.Energy_From_Grid[s, y, t] * model.National_Grid_Specific_CO2_emissions / 1e3 for t in model.periods)
        return model.Scenario_GRID_emission[s] == Total_Grid_Emission
    
    "Grid constraints" 
    def Maximum_Power_From_Grid(model,s,y,t):
        if y < model.Year_Grid_Connection or model.Grid_Availability[s, y, t] == 0:
            return model.Energy_From_Grid[s,y,t] == 0
        else:
            return model.Energy_From_Grid[s,y,t] <= model.Maximum_Grid_Power*1000*model.Delta_Time
    
    def Maximum_Power_To_Grid(model,s,y,t):
        if y < model.Year_Grid_Connection or model.Grid_Connection_Type == 1 or model.Grid_Availability[s, y, t] == 0:
            return model.Energy_To_Grid[s, y, t] == 0
        elif model.Grid_Connection_Type == 0:
            return model.Energy_To_Grid[s, y, t] <= model.Maximum_Grid_Power*1000*model.Delta_Time
        
    def Single_Flow_Energy_To_Grid(model,s,yt,ut,t):
        return model.Energy_To_Grid[s,yt,t] <= model.Single_Flow_Grid[s,yt,t]*model.Large_Constant
        
    def Single_Flow_Energy_From_Grid(model,s,yt,ut,t):
        return model.Energy_From_Grid[s,yt,t] <= (1-model.Single_Flow_Grid[s,yt,t])*model.Large_Constant
     
#%% 
# --- Brownfield ---

class Constraints_Brownfield():
    current_directory = os.path.dirname(os.path.abspath(__file__))
    inputs_directory = os.path.join(current_directory, '..', 'Inputs')
    data_file_path = os.path.join(inputs_directory, 'Parameters.dat')
    Data_import = open(data_file_path).readlines()
    for i in range(len(Data_import)):
        if "param: Fuel_Specific_Cost_Calculation" in Data_import[i]:      
            Fuel_Specific_Cost_Calculation = int((re.findall('\d+',Data_import[i])[0]))

    "Objective function"
    def Net_Present_Cost_Obj(model): 
        return (sum(model.Scenario_Net_Present_Cost[s]*model.Scenario_Weight[s] for s in model.scenarios))
    
    def CO2_emission_Obj(model):
        return (sum(model.Scenario_CO2_emission[s]*model.Scenario_Weight[s] for s in model.scenarios))
    
    def Total_Variable_Cost_Obj(model):
        return (sum(model.Total_Scenario_Variable_Cost_NonAct[s]*model.Scenario_Weight[s] for s in model.scenarios))
    
    
    "Net Present Cost"
    def Net_Present_Cost(model):   
        return model.Net_Present_Cost == (sum(model.Scenario_Net_Present_Cost[s]*model.Scenario_Weight[s] for s in model.scenarios))
    
    # def Scenario_Net_Present_Cost(model,s): 
    #     foo = []
    #     for g in range(1,model.Generator_Types+1):
    #             foo.append((s,g))            
    #     Fuel_Cost = sum(model.Total_Fuel_Cost_Act[s,g] for s,g in foo)    
    #     return model.Scenario_Net_Present_Cost[s] == (model.Investment_Cost + model.Operation_Maintenance_Cost_Act + model.Battery_Replacement_Cost_Act[s] 
    #             + model.Scenario_Lost_Load_Cost_Act[s] + Fuel_Cost - model.Salvage_Value)   
    
    def Scenario_Net_Present_Cost(model,s): 
        return model.Scenario_Net_Present_Cost[s] == (model.Investment_Cost + model.Total_Scenario_Variable_Cost_Act[s] - model.Salvage_Value)   
    
    def Total_Variable_Cost(model):
        return model.Total_Variable_Cost == (sum(model.Total_Scenario_Variable_Cost_NonAct[s]*model.Scenario_Weight[s] for s in model.scenarios))
    
    def CO2_emission(model):
        return model.CO2_emission == (sum(model.Scenario_CO2_emission[s]*model.Scenario_Weight[s] for s in model.scenarios))
    
    def Scenario_CO2_emission(model,s):
        if model.Grid_Connection == 1:
            if model.Model_Components == 0:
                return model.Scenario_CO2_emission[s] ==  (model.RES_emission + model.GEN_emission + model.BESS_emission + model.Scenario_FUEL_emission[s] + model.Scenario_GRID_emission[s])
            if model.Model_Components == 1:
                return model.Scenario_CO2_emission[s] ==  (model.RES_emission + model.BESS_emission + model.Scenario_GRID_emission[s])
            if model.Model_Components == 2:
                return model.Scenario_CO2_emission[s] ==  (model.RES_emission + model.GEN_emission + model.Scenario_FUEL_emission[s] + model.Scenario_GRID_emission[s])
        else:
            if model.Model_Components == 0:
                return model.Scenario_CO2_emission[s] ==  (model.RES_emission + model.GEN_emission + model.BESS_emission + model.Scenario_FUEL_emission[s])
            if model.Model_Components == 1:
                return model.Scenario_CO2_emission[s] ==  (model.RES_emission + model.BESS_emission)
            if model.Model_Components == 2:
                return model.Scenario_CO2_emission[s] ==  (model.RES_emission + model.GEN_emission + model.Scenario_FUEL_emission[s])
    
    "Investment cost"
    def Investment_Cost(model):  
        upgrade_years_list = [1 for i in range(len(model.steps))]
        s_dur = model.Step_Duration 
        for i in range(1, len(model.steps)): 
            upgrade_years_list[i] = upgrade_years_list[i-1] + s_dur  
        yu_tuples_list = [[] for i in model.years]  
        for y in model.years:      
            for i in range(len(upgrade_years_list)-1):
                if y >= upgrade_years_list[i] and y < upgrade_years_list[i+1]:
                    yu_tuples_list[y-1] = (y, model.steps[i+1])          
                elif y >= upgrade_years_list[-1]:
                    yu_tuples_list[y-1] = (y, len(model.steps))            
        tup_list = [[] for i in range(len(model.steps)-1)]  
        for i in range(0, len(model.steps) - 1):
            tup_list[i] = yu_tuples_list[model.Step_Duration*i + model.Step_Duration] 
          
        Inv_Ren = sum(((model.RES_Units[1,r]*model.RES_Nominal_Capacity[r]-model.RES_capacity[r])*model.RES_Specific_Investment_Cost[r])
                        + sum((((model.RES_Units[ut,r] - model.RES_Units[ut-1,r])*model.RES_Nominal_Capacity[r]*model.RES_Specific_Investment_Cost[r]))/((1+model.Discount_Rate)**(yt-1))
                        for (yt,ut) in tup_list) for r in model.renewable_sources)  
        Inv_Gen = sum(((model.Generator_Nominal_Capacity[1,g]-model.Generator_capacity[g])*model.Generator_Specific_Investment_Cost[g])
                        + sum((((model.Generator_Nominal_Capacity[ut,g] - model.Generator_Nominal_Capacity[ut-1,g])*model.Generator_Specific_Investment_Cost[g]))/((1+model.Discount_Rate)**(yt-1))
                        for (yt,ut) in tup_list) for g in model.generator_types)
        Inv_Bat = (((model.Battery_Nominal_Capacity[1]-model.Battery_capacity)*model.Battery_Specific_Investment_Cost)
                        + sum((((model.Battery_Nominal_Capacity[ut] - model.Battery_Nominal_Capacity[ut-1])*model.Battery_Specific_Investment_Cost))/((1+model.Discount_Rate)**(yt-1))
                        for (yt,ut) in tup_list))
        # Fuel cell: investment cost like the other components: step 1 plus the discounted upgrades; existing capacity is not paid again. x Fuel_Cell_Connection, so 0 without a fuel cell
        Inv_FC = model.Fuel_Cell_Connection * sum(((model.Fuel_Cell_Nominal_Capacity[1,fc]-model.Fuel_Cell_capacity[fc])*model.Fuel_Cell_Specific_Investment_Cost[fc])
                        + sum((((model.Fuel_Cell_Nominal_Capacity[ut,fc] - model.Fuel_Cell_Nominal_Capacity[ut-1,fc])*model.Fuel_Cell_Specific_Investment_Cost[fc]))/((1+model.Discount_Rate)**(yt-1))
                        for (yt,ut) in tup_list) for fc in model.fuel_cell_types)
        Inv_Grid = 0
        for y in model.years:
            if y >= model.Year_Grid_Connection:
                Inv_Grid += (model.Grid_Connection_Cost * model.Grid_Distance)/((1+model.Discount_Rate)**(y-1)) 
        
        if model.Model_Components == 0:
            investment_cost = Inv_Ren + Inv_Gen + Inv_Bat + Inv_FC
            if model.Grid_Connection: investment_cost += Inv_Grid
            return model.Investment_Cost == investment_cost 
        if model.Model_Components == 1:
            investment_cost = Inv_Ren + Inv_Bat + Inv_FC
            if model.Grid_Connection: investment_cost += Inv_Grid
            return model.Investment_Cost == investment_cost      
        if model.Model_Components == 2:
            investment_cost = Inv_Ren + Inv_Gen + Inv_FC
            if model.Grid_Connection: investment_cost += Inv_Grid
            return model.Investment_Cost == investment_cost  
    
    def Investment_Cost_Limit(model):
        return model.Investment_Cost <= model.Investment_Cost_Limit
    
    "Fixed O&M costs"
    def Operation_Maintenance_Cost_Act(model):
        OyM_Ren = sum(sum((model.RES_Units[ut,r]*model.RES_Nominal_Capacity[r]*model.RES_Specific_Investment_Cost[r]*model.RES_Specific_OM_Cost[r])/((
                        1+model.Discount_Rate)**yt)for (yt,ut) in model.years_steps)for r in model.renewable_sources)    
        OyM_Gen = sum(sum((model.Generator_Nominal_Capacity[ut,g]*model.Generator_Specific_Investment_Cost[g]*model.Generator_Specific_OM_Cost[g])/((
                        1+model.Discount_Rate)**yt)for (yt,ut) in model.years_steps)for g in model.generator_types)
        OyM_Bat = sum((model.Battery_Nominal_Capacity[ut]*model.Battery_Specific_Investment_Cost*model.Battery_Specific_OM_Cost)/((
                        1+model.Discount_Rate)**yt)for (yt,ut) in model.years_steps)
        # Fuel cell: yearly O&M = installed capacity x investment cost x O&M fraction, like the genset
        OyM_FC = model.Fuel_Cell_Connection * sum(sum((model.Fuel_Cell_Nominal_Capacity[ut,fc]*model.Fuel_Cell_Specific_Investment_Cost[fc]*model.Fuel_Cell_Specific_OM_Cost[fc])/((
                        1+model.Discount_Rate)**yt) for (yt,ut) in model.years_steps) for fc in model.fuel_cell_types)
        OyM_Grid = 0
        for y in model.years:
            if y >= model.Year_Grid_Connection:
                OyM_Grid += (model.Grid_Connection_Cost * model.Grid_Distance * model.Grid_Maintenance_Cost)/((1+model.Discount_Rate)**(y)) 
        
        if model.Model_Components == 0:
            cost = OyM_Ren + OyM_Gen + OyM_Bat + OyM_FC
            if model.Grid_Connection: cost += OyM_Grid
            return model.Operation_Maintenance_Cost_Act == cost
        if model.Model_Components == 1:
            cost = OyM_Ren + OyM_Bat + OyM_FC
            if model.Grid_Connection: cost += OyM_Grid
            return model.Operation_Maintenance_Cost_Act == cost
        if model.Model_Components == 2:
            cost = OyM_Ren + OyM_Gen + OyM_FC
            if model.Grid_Connection: cost += OyM_Grid
            return model.Operation_Maintenance_Cost_Act == cost 
    
    def Operation_Maintenance_Cost_NonAct(model):
        OyM_Ren = sum(sum((model.RES_Units[ut,r]*model.RES_Nominal_Capacity[r]*model.RES_Specific_Investment_Cost[r]*model.RES_Specific_OM_Cost[r])
                        for (yt,ut) in model.years_steps)for r in model.renewable_sources)    
        OyM_Gen = sum(sum((model.Generator_Nominal_Capacity[ut,g]*model.Generator_Specific_Investment_Cost[g]*model.Generator_Specific_OM_Cost[g])
                        for (yt,ut) in model.years_steps)for g in model.generator_types)
        OyM_Bat = sum((model.Battery_Nominal_Capacity[ut]*model.Battery_Specific_Investment_Cost*model.Battery_Specific_OM_Cost)
                        for (yt,ut) in model.years_steps)
        # Fuel cell: yearly O&M = installed capacity x investment cost x O&M fraction, like the genset
        OyM_FC = model.Fuel_Cell_Connection * sum(sum(model.Fuel_Cell_Nominal_Capacity[ut,fc]*model.Fuel_Cell_Specific_Investment_Cost[fc]*model.Fuel_Cell_Specific_OM_Cost[fc]
                        for (yt,ut) in model.years_steps) for fc in model.fuel_cell_types)
        OyM_Grid = 0
        for y in model.years:
            if y >= model.Year_Grid_Connection:
                OyM_Grid += (model.Grid_Connection_Cost * model.Grid_Distance * model.Grid_Maintenance_Cost)
        
        if model.Model_Components == 0:
            cost = OyM_Ren + OyM_Gen + OyM_Bat + OyM_FC
            if model.Grid_Connection: cost += OyM_Grid
            return model.Operation_Maintenance_Cost_NonAct == cost 
        if model.Model_Components == 1:
            cost = OyM_Ren + OyM_Bat + OyM_FC
            if model.Grid_Connection: cost += OyM_Grid
            return model.Operation_Maintenance_Cost_NonAct == cost 
        if model.Model_Components == 2:
            cost = OyM_Ren + OyM_Gen + OyM_FC
            if model.Grid_Connection: cost += OyM_Grid
            return model.Operation_Maintenance_Cost_NonAct == cost  
    
    "Variable costs"
    def Total_Variable_Cost_Act(model):
        return model.Total_Variable_Cost_Act == (sum(model.Total_Scenario_Variable_Cost_Act[s]*model.Scenario_Weight[s] for s in model.scenarios))
    
    def Scenario_Variable_Cost_Act(model, s):
        foo = []
        for g in range(1,model.Generator_Types+1):
                foo.append((s,g))   
        Fuel_Cost = sum(model.Total_Fuel_Cost_Act[s,g] for s,g in foo)   
        # Fuel cell: biogas cost; added below to the variable cost together with the stack replacement cost (FC_Replacement_Cost)
        Fuel_Cell_Fuel_Cost = model.Fuel_Cell_Connection * sum(model.Fuel_Cell_Total_Fuel_Cost_Act[s,fc] for fc in model.fuel_cell_types)
        if model.Grid_Connection == 1:
            Electricity_Cost = model.Total_Electricity_Cost_Act[s] 
            if model.Grid_Connection_Type == 0:
                Electricity_Revenues = model.Total_Revenues_Act[s]
            else: Electricity_Revenues = 0
        else:
            Electricity_Cost = 0
            Electricity_Revenues = 0    
        
        if model.Model_Components == 0:
            return model.Total_Scenario_Variable_Cost_Act[s] == model.Operation_Maintenance_Cost_Act + model.Battery_Replacement_Cost_Act[s] + model.Fuel_Cell_Connection*model.FC_Replacement_Cost_Act + model.Scenario_Lost_Load_Cost_Act[s] + Fuel_Cost + Fuel_Cell_Fuel_Cost + Electricity_Cost - Electricity_Revenues
        if model.Model_Components == 1:
            return model.Total_Scenario_Variable_Cost_Act[s] == model.Operation_Maintenance_Cost_Act + model.Battery_Replacement_Cost_Act[s] + model.Fuel_Cell_Connection*model.FC_Replacement_Cost_Act + model.Scenario_Lost_Load_Cost_Act[s] + Fuel_Cell_Fuel_Cost + Electricity_Cost - Electricity_Revenues
        if model.Model_Components == 2:
            return model.Total_Scenario_Variable_Cost_Act[s] == model.Operation_Maintenance_Cost_Act + model.Fuel_Cell_Connection*model.FC_Replacement_Cost_Act + model.Scenario_Lost_Load_Cost_Act[s] + Fuel_Cost + Fuel_Cell_Fuel_Cost + Electricity_Cost - Electricity_Revenues
    
    def Scenario_Variable_Cost_NonAct(model, s): 
        foo = []
        for g in range(1,model.Generator_Types+1):
                foo.append((s,g))   
        Fuel_Cost = sum(model.Total_Fuel_Cost_NonAct[s,g] for s,g in foo)  
        # Fuel cell: biogas cost; added below to the variable cost together with the stack replacement cost (FC_Replacement_Cost)
        Fuel_Cell_Fuel_Cost = model.Fuel_Cell_Connection * sum(model.Fuel_Cell_Total_Fuel_Cost_NonAct[s,fc] for fc in model.fuel_cell_types)
        if model.Grid_Connection == 1:
            Electricity_Cost = model.Total_Electricity_Cost_NonAct[s] 
            if model.Grid_Connection_Type == 0:
                Electricity_Revenues = model.Total_Revenues_NonAct[s]
            else: Electricity_Revenues = 0
        else:
            Electricity_Cost = 0
            Electricity_Revenues = 0     
        
        if model.Model_Components == 0:
            return model.Total_Scenario_Variable_Cost_NonAct[s] == model.Operation_Maintenance_Cost_NonAct + model.Battery_Replacement_Cost_NonAct[s] + model.Fuel_Cell_Connection*model.FC_Replacement_Cost_NonAct + model.Scenario_Lost_Load_Cost_NonAct[s] + Fuel_Cost + Fuel_Cell_Fuel_Cost + Electricity_Cost - Electricity_Revenues
        if model.Model_Components == 1:
            return model.Total_Scenario_Variable_Cost_NonAct[s] == model.Operation_Maintenance_Cost_NonAct + model.Battery_Replacement_Cost_NonAct[s] + model.Fuel_Cell_Connection*model.FC_Replacement_Cost_NonAct + model.Scenario_Lost_Load_Cost_NonAct[s] + Fuel_Cell_Fuel_Cost + Electricity_Cost - Electricity_Revenues
        if model.Model_Components == 2:
            return model.Total_Scenario_Variable_Cost_NonAct[s] == model.Operation_Maintenance_Cost_NonAct + model.Fuel_Cell_Connection*model.FC_Replacement_Cost_NonAct + model.Scenario_Lost_Load_Cost_NonAct[s] + Fuel_Cost + Fuel_Cell_Fuel_Cost + Electricity_Cost - Electricity_Revenues
    
    def Scenario_Lost_Load_Cost_Act(model,s):    
        Cost_Lost_Load = 0         
        for y in range(1, model.Years +1):
            Num = sum(model.Lost_Load[s,y,t]*model.Lost_Load_Specific_Cost for t in model.periods)
            Cost_Lost_Load += Num/((1+model.Discount_Rate)**y)
        return  model.Scenario_Lost_Load_Cost_Act[s] == Cost_Lost_Load
    
    def Scenario_Lost_Load_Cost_NonAct(model,s):
        Cost_Lost_Load = 0         
        for y in range(1, model.Years +1):
            Num = sum(model.Lost_Load[s,y,t]*model.Lost_Load_Specific_Cost for t in model.periods)
            Cost_Lost_Load += Num
        return  model.Scenario_Lost_Load_Cost_NonAct[s] == Cost_Lost_Load
    
    if Fuel_Specific_Cost_Calculation == 0:
        def Total_Fuel_Cost_Act(model,s,g):
            Fuel_Cost_Tot = 0
            for y in range(1, model.Years +1):
                Num = sum(model.Generator_Energy_Production[s,y,g,t]*model.Generator_Marginal_Cost_1[g] for t in model.periods)
                Fuel_Cost_Tot += Num/((1+model.Discount_Rate)**y)
            return model.Total_Fuel_Cost_Act[s,g] == Fuel_Cost_Tot
        
        def Total_Fuel_Cost_NonAct(model,s,g):
            Fuel_Cost_Tot = 0
            for y in range(1, model.Years +1):
                Num = sum(model.Generator_Energy_Production[s,y,g,t]*model.Generator_Marginal_Cost_1[g] for t in model.periods)
                Fuel_Cost_Tot += Num
            return model.Total_Fuel_Cost_NonAct[s,g] == Fuel_Cost_Tot
    else:
        def Total_Fuel_Cost_Act(model,s,g):
            Fuel_Cost_Tot = 0
            for y in range(1, model.Years +1):
                Num = sum(model.Generator_Energy_Production[s,y,g,t]*model.Generator_Marginal_Cost[g,y] for t in model.periods)
                Fuel_Cost_Tot += Num/((1+model.Discount_Rate)**y)
            return model.Total_Fuel_Cost_Act[s,g] == Fuel_Cost_Tot
        
        def Total_Fuel_Cost_NonAct(model,s,g):
            Fuel_Cost_Tot = 0
            for y in range(1, model.Years +1):
                Num = sum(model.Generator_Energy_Production[s,y,g,t]*model.Generator_Marginal_Cost[g,y] for t in model.periods)
                Fuel_Cost_Tot += Num
            return model.Total_Fuel_Cost_NonAct[s,g] == Fuel_Cost_Tot

    # Fuel cell: discounted biogas cost = energy / (LHV x efficiency) x biogas price, the price rising each year by the cost rate
    def Total_Fuel_Cell_Fuel_Cost_Act(model,s,fc):
        Fuel_Cost_Tot = 0
        for y in range(1, model.Years + 1):
            # Fuel_Cell_Fuel_Specific_Start_Cost and Fuel_Cell_Fuel_LHV are both per m3 of raw biogas, so the
            # volumes below are m3 biogas and the biogas price is used directly.
            fuel_price = (model.Fuel_Cell_Fuel_Specific_Start_Cost[fc]
                          * ((1 + model.Fuel_Cell_Fuel_Specific_Cost_Rate[fc])**(y-1)))
            Num = sum(model.Fuel_Cell_Energy_Production[s,y,fc,t] * fuel_price /
                      (model.Fuel_Cell_Fuel_LHV[fc] * model.Fuel_Cell_Efficiency[fc]) for t in model.periods)
            Fuel_Cost_Tot += Num / ((1 + model.Discount_Rate)**y)
        return model.Fuel_Cell_Total_Fuel_Cost_Act[s,fc] == Fuel_Cost_Tot

    # Fuel cell: same biogas cost, not discounted
    def Total_Fuel_Cell_Fuel_Cost_NonAct(model,s,fc):
        Fuel_Cost_Tot = 0
        for y in range(1, model.Years + 1):
            # Fuel_Cell_Fuel_Specific_Start_Cost and Fuel_Cell_Fuel_LHV are both per m3 of raw biogas, so the
            # volumes below are m3 biogas and the biogas price is used directly.
            fuel_price = (model.Fuel_Cell_Fuel_Specific_Start_Cost[fc]
                          * ((1 + model.Fuel_Cell_Fuel_Specific_Cost_Rate[fc])**(y-1)))
            Num = sum(model.Fuel_Cell_Energy_Production[s,y,fc,t] * fuel_price /
                      (model.Fuel_Cell_Fuel_LHV[fc] * model.Fuel_Cell_Efficiency[fc]) for t in model.periods)
            Fuel_Cost_Tot += Num
        return model.Fuel_Cell_Total_Fuel_Cost_NonAct[s,fc] == Fuel_Cost_Tot

    def Total_Electricity_Cost_Act(model,s): 
        Electricity_Cost_Tot = 0
        for y in range(1, model.Years +1):
            if y >= model.Year_Grid_Connection:
                Num = sum(model.Energy_From_Grid[s,y,t]*model.Grid_Availability[s,y,t]*model.Grid_Purchased_El_Price/1000  for t in model.periods)
                Electricity_Cost_Tot += Num/((1+model.Discount_Rate)**y)
        return model.Total_Electricity_Cost_Act[s] == Electricity_Cost_Tot
       
    def Total_Electricity_Cost_NonAct(model,s): 
        Electricity_Cost_Tot = 0
        for y in range(1, model.Years +1):
            if y >= model.Year_Grid_Connection:
                Electricity_Cost_Tot += sum(model.Energy_From_Grid[s,y,t]*model.Grid_Availability[s,y,t]*model.Grid_Purchased_El_Price/1000  for t in model.periods)
        return model.Total_Electricity_Cost_NonAct[s] == Electricity_Cost_Tot
    
    
    def Total_Revenues_NonAct(model,s): 
        Revenues_Yearly = [0 for y in model.years]
        for y in range(1, model.Years +1):
            Revenues_Yearly[y-1] = sum(model.Energy_To_Grid[s,y,t]*model.Grid_Availability[s,y,t] * model.Grid_Sold_El_Price/1000 for t in model.periods)
        return model.Total_Revenues_NonAct [s] == sum(Revenues_Yearly[y-1] for y in model.years)
    
    def Total_Revenues_Act(model,s): 
        Revenues_Yearly = [0 for y in model.years]
        for y in range(1,model.Years+1):
            Revenues_Yearly [y-1] = sum(model.Energy_To_Grid[s,y,t]*model.Grid_Availability[s,y,t] * model.Grid_Sold_El_Price/1000 for t in model.periods)
        return model.Total_Revenues_Act [s] == sum(Revenues_Yearly[y-1]/((1+model.Discount_Rate)**y)  for y in model.years)
    
    def Battery_Replacement_Cost_Act(model,s):
        Battery_cost_in = [0 for y in model.years]
        Battery_cost_out = [0 for y in model.years]
        Battery_Yearly_cost = [0 for y in model.years]    
        for y in range(1,model.Years+1):    
            Battery_cost_in[y-1] = sum(model.Battery_Inflow[s,y,t]*model.Unitary_Battery_Replacement_Cost for t in model.periods)
            Battery_cost_out[y-1] = sum(model.Battery_Outflow[s,y,t]*model.Unitary_Battery_Replacement_Cost for t in model.periods)
            Battery_Yearly_cost[y-1] = Battery_cost_in[y-1] + Battery_cost_out[y-1]
        return model.Battery_Replacement_Cost_Act[s] == sum(Battery_Yearly_cost[y-1]/((1+model.Discount_Rate)**y) for y in model.years) 
        
    def Battery_Replacement_Cost_NonAct(model,s):
        Battery_cost_in = [0 for y in model.years]
        Battery_cost_out = [0 for y in model.years]
        Battery_Yearly_cost = [0 for y in model.years]    
        for y in range(1,model.Years+1):    
            Battery_cost_in[y-1] = sum(model.Battery_Inflow[s,y,t]*model.Unitary_Battery_Replacement_Cost for t in model.periods)
            Battery_cost_out[y-1] = sum(model.Battery_Outflow[s,y,t]*model.Unitary_Battery_Replacement_Cost for t in model.periods)
            Battery_Yearly_cost[y-1] = Battery_cost_in[y-1] + Battery_cost_out[y-1]
        return model.Battery_Replacement_Cost_NonAct[s] == sum(Battery_Yearly_cost[y-1] for y in model.years)  
    
    # Fuel cell: stack replacement: a new stack every Fuel_Cell_Stack_Lifetime years, costing a fraction of the investment cost (discounted)
    def FC_Replacement_Cost_Act(model):
        # A new stack is bought at the end of every Fuel_Cell_Stack_Lifetime years. Example: lifetime 8,
        # project 20 years: a new stack in year 8 and in year 16. The first stack is part of the investment
        # cost, and no stack is bought in the last year, as it would not be used any more.
        FC_Yearly_cost = [0 for y in model.years]                                            # Stack cost per project year [USD], 0 to start with.
        for fc in model.fuel_cell_types:
            for (y,ut) in model.years_steps:                                                 # y = project year, ut = investment step active in that year
                if y % model.Fuel_Cell_Stack_Lifetime[fc] == 0 and y < model.Years:          # y is exactly a multiple of the stack lifetime (8, 16, ...) and not the last year: a new stack in year y
                    FC_Yearly_cost[y-1] += (model.Fuel_Cell_Nominal_Capacity[ut,fc]          # Add to year y (position y-1): SOFC capacity in year y [W] (existing + new: the existing stack is treated as new at the start) * SOFC specific investment cost [USD/W] * fraction of the investment cost that is the stack [-]
                                            *model.Fuel_Cell_Specific_Investment_Cost[fc]
                                            *model.Fuel_Cell_Stack_Replacement_Fraction[fc])
        return model.FC_Replacement_Cost_Act == sum(FC_Yearly_cost[y-1]/((1+model.Discount_Rate)**y) for y in model.years) # Sum over all years, the cost of year y discounted to today by (1+r)^y [USD]

    # Fuel cell: same stack replacement cost, not discounted
    def FC_Replacement_Cost_NonAct(model):
        # Same stack costs per year as FC_Replacement_Cost_Act, but not discounted.
        FC_Yearly_cost = [0 for y in model.years]                                            # Stack cost per project year [USD], 0 to start with.
        for fc in model.fuel_cell_types:
            for (y,ut) in model.years_steps:
                if y % model.Fuel_Cell_Stack_Lifetime[fc] == 0 and y < model.Years:          # y is exactly a multiple of the stack lifetime (8, 16, ...) and not the last year: a new stack in year y
                    FC_Yearly_cost[y-1] += (model.Fuel_Cell_Nominal_Capacity[ut,fc]          # Add to year y (position y-1): SOFC capacity in year y [W] (existing + new: the existing stack is treated as new at the start) * SOFC specific investment cost [USD/W] * fraction of the investment cost that is the stack [-]
                                            *model.Fuel_Cell_Specific_Investment_Cost[fc]
                                            *model.Fuel_Cell_Stack_Replacement_Fraction[fc])
        return model.FC_Replacement_Cost_NonAct == sum(FC_Yearly_cost[y-1] for y in model.years) # Sum over all years, not discounted [USD]

    "Salvage Value"
    
    
    "Salvage Value"
    def Salvage_Value(model):   
        upgrade_years_list = [1 for i in range(len(model.steps))]
        s_dur = model.Step_Duration
        for i in range(1, len(model.steps)): 
            upgrade_years_list[i] = upgrade_years_list[i-1] + s_dur
        yu_tuples_list = [[] for i in model.years]
        for y in model.years:    
            for i in range(len(upgrade_years_list)-1):
                if y >= upgrade_years_list[i] and y < upgrade_years_list[i+1]:
                    yu_tuples_list[y-1] = (y, model.steps[i+1])        
                elif y >= upgrade_years_list[-1]:
                    yu_tuples_list[y-1] = (y, len(model.steps))          
        tup_list = [[] for i in range(len(model.steps)-1)]
        for i in range(0, len(model.steps) - 1):
            tup_list[i] = yu_tuples_list[s_dur*i + s_dur]
    
        if model.Steps_Number == 1:    
            SV_Ren_1 = sum(((model.RES_Units[1,r]*model.RES_Nominal_Capacity[r])-model.RES_capacity[r])*model.RES_Specific_Investment_Cost[r] * (model.RES_Lifetime[r]-model.Years)/model.RES_Lifetime[r] / 
                            ((1 + model.Discount_Rate)**(model.Years)) for r in model.renewable_sources)+sum((model.RES_capacity[r])*model.RES_Specific_Investment_Cost[r] * (model.RES_Lifetime[r]-model.RES_years[r]-model.Years)/model.RES_Lifetime[r] / 
                            ((1 + model.Discount_Rate)**(model.Years)) for r in model.renewable_sources)        
            SV_Ren_2 = 0 
            SV_Ren_3 = 0    
            SV_Gen_1 = sum((model.Generator_Nominal_Capacity[1,g]-model.Generator_capacity[g])*model.Generator_Specific_Investment_Cost[g] * (model.Generator_Lifetime[g]-model.Years)/model.Generator_Lifetime[g] / 
                            ((1 + model.Discount_Rate)**(model.Years)) for g in model.generator_types)+sum(model.Generator_capacity[g]*model.Generator_Specific_Investment_Cost[g] * (model.Generator_Lifetime[g]-model.GEN_years[g]-model.Years)/model.Generator_Lifetime[g] / 
                            ((1 + model.Discount_Rate)**(model.Years)) for g in model.generator_types)        
            SV_Gen_2 = 0
            SV_Gen_3 = 0
            # Fuel cell: salvage value of the fuel cell without its stack, same rule as the genset (SV_FC_1/2/3 per investment step)
            SV_FC_1 = sum(((model.Fuel_Cell_Nominal_Capacity[1,fc]-model.Fuel_Cell_capacity[fc])*model.Fuel_Cell_Specific_Investment_Cost[fc]*(1-model.Fuel_Cell_Stack_Replacement_Fraction[fc]) * (model.Fuel_Cell_Lifetime[fc]-model.Years)/model.Fuel_Cell_Lifetime[fc] /   # Without the stack fraction: the stack does not last Fuel_Cell_Lifetime, see SV_FC_Stack
                            ((1 + model.Discount_Rate)**(model.Years))) for fc in model.fuel_cell_types) + sum(model.Fuel_Cell_capacity[fc]*model.Fuel_Cell_Specific_Investment_Cost[fc]*(1-model.Fuel_Cell_Stack_Replacement_Fraction[fc]) * (model.Fuel_Cell_Lifetime[fc]-model.Fuel_Cell_years[fc]-model.Years)/model.Fuel_Cell_Lifetime[fc] / 
                            ((1 + model.Discount_Rate)**(model.Years)) for fc in model.fuel_cell_types)
            SV_FC_2 = 0
            SV_FC_3 = 0
            SV_Grid = model.Grid_Distance*model.Grid_Connection_Cost*model.Grid_Connection / ((1 + model.Discount_Rate)**(model.Years - model.Year_Grid_Connection)) 
    
        if model.Steps_Number == 2:    
            yt_last_up = upgrade_years_list[1]       
            SV_Ren_1 = sum(((model.RES_Units[1,r]*model.RES_Nominal_Capacity[r])-model.RES_capacity[r])*model.RES_Specific_Investment_Cost[r] * (model.RES_Lifetime[r]-model.Years)/model.RES_Lifetime[r] / 
                            ((1 + model.Discount_Rate)**(model.Years)) for r in model.renewable_sources)+sum((model.RES_capacity[r])*model.RES_Specific_Investment_Cost[r] * (model.RES_Lifetime[r]-model.RES_years[r]-model.Years)/model.RES_Lifetime[r] / 
                            ((1 + model.Discount_Rate)**(model.Years)) for r in model.renewable_sources)
            SV_Ren_2 = sum((model.RES_Units[2,r]-model.RES_Units[1,r])*model.RES_Nominal_Capacity[r]*model.RES_Specific_Investment_Cost[r] * (model.RES_Lifetime[r]+(yt_last_up-1)-model.Years)/model.RES_Lifetime[r] / 
                            ((1 + model.Discount_Rate)**(model.Years)) for r in model.renewable_sources)        
            SV_Ren_3 = 0    
            SV_Gen_1 = sum((model.Generator_Nominal_Capacity[1,g]-model.Generator_capacity[g])*model.Generator_Specific_Investment_Cost[g] * (model.Generator_Lifetime[g]-model.Years)/model.Generator_Lifetime[g] / 
                            ((1 + model.Discount_Rate)**(model.Years)) for g in model.generator_types)+sum(model.Generator_capacity[g]*model.Generator_Specific_Investment_Cost[g] * (model.Generator_Lifetime[g]-model.GEN_years[g]-model.Years)/model.Generator_Lifetime[g] / 
                            ((1 + model.Discount_Rate)**(model.Years)) for g in model.generator_types)        
            SV_Gen_2 = sum((model.Generator_Nominal_Capacity[2,g]-model.Generator_Nominal_Capacity[1,g])*model.Generator_Specific_Investment_Cost[g] * (model.Generator_Lifetime[g]+(yt_last_up-1)-model.Years)/model.Generator_Lifetime[g] / 
                            ((1 + model.Discount_Rate)**(model.Years)) for g in model.generator_types)
            SV_Gen_3 = 0
            # Fuel cell: salvage value of the fuel cell without its stack, same rule as the genset (SV_FC_1/2/3 per investment step)
            SV_FC_1 = sum(((model.Fuel_Cell_Nominal_Capacity[1,fc]-model.Fuel_Cell_capacity[fc])*model.Fuel_Cell_Specific_Investment_Cost[fc]*(1-model.Fuel_Cell_Stack_Replacement_Fraction[fc]) * (model.Fuel_Cell_Lifetime[fc]-model.Years)/model.Fuel_Cell_Lifetime[fc] /   # Without the stack fraction: the stack does not last Fuel_Cell_Lifetime, see SV_FC_Stack
                            ((1 + model.Discount_Rate)**(model.Years))) for fc in model.fuel_cell_types) + sum(model.Fuel_Cell_capacity[fc]*model.Fuel_Cell_Specific_Investment_Cost[fc]*(1-model.Fuel_Cell_Stack_Replacement_Fraction[fc]) * (model.Fuel_Cell_Lifetime[fc]-model.Fuel_Cell_years[fc]-model.Years)/model.Fuel_Cell_Lifetime[fc] / 
                            ((1 + model.Discount_Rate)**(model.Years)) for fc in model.fuel_cell_types)
            SV_FC_2 = sum((model.Fuel_Cell_Nominal_Capacity[2,fc]-model.Fuel_Cell_Nominal_Capacity[1,fc])*model.Fuel_Cell_Specific_Investment_Cost[fc]*(1-model.Fuel_Cell_Stack_Replacement_Fraction[fc]) * (model.Fuel_Cell_Lifetime[fc]+(yt_last_up-1)-model.Years)/model.Fuel_Cell_Lifetime[fc] /   # Without the stack fraction: the stack does not last Fuel_Cell_Lifetime, see SV_FC_Stack
                            ((1 + model.Discount_Rate)**(model.Years)) for fc in model.fuel_cell_types)
            SV_FC_3 = 0
            SV_Grid = model.Grid_Distance*model.Grid_Connection_Cost*model.Grid_Connection / ((1 + model.Discount_Rate)**(model.Years - model.Year_Grid_Connection)) 
            
        if model.Steps_Number > 2:
            tup_list_2 = [[] for i in range(len(model.steps)-2)]
            for i in range(len(model.steps) - 2):
                tup_list_2[i] = yu_tuples_list[s_dur*i + s_dur]
            yt_last_up = upgrade_years_list[-1]
            ut_last_up = tup_list[-1][1]    
            ut_seclast_up = tup_list[-2][1]
    
            SV_Ren_1 = sum(((model.RES_Units[1,r]*model.RES_Nominal_Capacity[r])-model.RES_capacity[r])*model.RES_Specific_Investment_Cost[r] * (model.RES_Lifetime[r]-model.Years)/model.RES_Lifetime[r] / 
                            ((1 + model.Discount_Rate)**(model.Years)) for r in model.renewable_sources)+sum(model.RES_capacity[r]*model.RES_Specific_Investment_Cost[r] * (model.RES_Lifetime[r]-model.RES_years[r]-model.Years)/model.RES_Lifetime[r] / 
                            ((1 + model.Discount_Rate)**(model.Years)) for r in model.renewable_sources)    
            SV_Ren_2 = sum((model.RES_Units[ut_last_up,r] - model.RES_Units[ut_seclast_up,r])*model.RES_Nominal_Capacity[r]*model.RES_Specific_Investment_Cost[r] * (model.RES_Lifetime[r]+(yt_last_up-1)-model.Years)/model.RES_Lifetime[r] / 
                            ((1 + model.Discount_Rate)**(model.Years)) for r in model.renewable_sources)
            SV_Ren_3 = sum(sum((model.RES_Units[ut,r] - model.RES_Units[ut-1,r])*model.RES_Nominal_Capacity[r]*model.RES_Specific_Investment_Cost[r] * (model.RES_Lifetime[r]+(yt-1)-model.Years)/model.RES_Lifetime[r] / 
                            ((1+model.Discount_Rate)**model.Years) for (yt,ut) in tup_list_2) for r in model.renewable_sources)        
            SV_Gen_1 = sum((model.Generator_Nominal_Capacity[1,g]-model.Generator_capacity[g])*model.Generator_Specific_Investment_Cost[g] * (model.Generator_Lifetime[g]-model.Years)/model.Generator_Lifetime[g] / 
                            ((1 + model.Discount_Rate)**(model.Years)) for g in model.generator_types)+sum(model.Generator_capacity[g]*model.Generator_Specific_Investment_Cost[g] * (model.Generator_Lifetime[g]-model.GEN_years[g]-model.Years)/model.Generator_Lifetime[g] / 
                            ((1 + model.Discount_Rate)**(model.Years)) for g in model.generator_types)
            SV_Gen_2 = sum((model.Generator_Nominal_Capacity[ut_last_up,g] - model.Generator_Nominal_Capacity[ut_seclast_up,g])*model.Generator_Specific_Investment_Cost[g] * (model.Generator_Lifetime[g]+(yt_last_up-1)-model.Years)/model.Generator_Lifetime[g] / 
                            ((1 + model.Discount_Rate)**(model.Years)) for g in model.generator_types)
            SV_Gen_3 = sum(sum((model.Generator_Nominal_Capacity[ut,g] - model.Generator_Nominal_Capacity[ut-1,g])*model.Generator_Specific_Investment_Cost[g] * (model.Generator_Lifetime[g]+(yt-1)-model.Years)/model.Generator_Lifetime[g] / 
                            ((1+model.Discount_Rate)**model.Years) for (yt,ut) in tup_list_2) for g in model.generator_types)
            # Fuel cell: salvage value of the fuel cell without its stack, same rule as the genset (SV_FC_1/2/3 per investment step)
            SV_FC_1 = sum(((model.Fuel_Cell_Nominal_Capacity[1,fc]-model.Fuel_Cell_capacity[fc])*model.Fuel_Cell_Specific_Investment_Cost[fc]*(1-model.Fuel_Cell_Stack_Replacement_Fraction[fc]) * (model.Fuel_Cell_Lifetime[fc]-model.Years)/model.Fuel_Cell_Lifetime[fc] /   # Without the stack fraction: the stack does not last Fuel_Cell_Lifetime, see SV_FC_Stack
                            ((1 + model.Discount_Rate)**(model.Years))) for fc in model.fuel_cell_types) + sum(model.Fuel_Cell_capacity[fc]*model.Fuel_Cell_Specific_Investment_Cost[fc]*(1-model.Fuel_Cell_Stack_Replacement_Fraction[fc]) * (model.Fuel_Cell_Lifetime[fc]-model.Fuel_Cell_years[fc]-model.Years)/model.Fuel_Cell_Lifetime[fc] / 
                            ((1 + model.Discount_Rate)**(model.Years)) for fc in model.fuel_cell_types)
            SV_FC_2 = sum((model.Fuel_Cell_Nominal_Capacity[ut_last_up,fc] - model.Fuel_Cell_Nominal_Capacity[ut_seclast_up,fc])*model.Fuel_Cell_Specific_Investment_Cost[fc]*(1-model.Fuel_Cell_Stack_Replacement_Fraction[fc]) * (model.Fuel_Cell_Lifetime[fc]+(yt_last_up-1)-model.Years)/model.Fuel_Cell_Lifetime[fc] /   # Without the stack fraction: the stack does not last Fuel_Cell_Lifetime, see SV_FC_Stack
                            ((1 + model.Discount_Rate)**(model.Years)) for fc in model.fuel_cell_types)
            SV_FC_3 = sum(sum((model.Fuel_Cell_Nominal_Capacity[ut,fc] - model.Fuel_Cell_Nominal_Capacity[ut-1,fc])*model.Fuel_Cell_Specific_Investment_Cost[fc]*(1-model.Fuel_Cell_Stack_Replacement_Fraction[fc]) * (model.Fuel_Cell_Lifetime[fc]+(yt-1)-model.Years)/model.Fuel_Cell_Lifetime[fc] /   # Without the stack fraction: the stack does not last Fuel_Cell_Lifetime, see SV_FC_Stack
                            ((1+model.Discount_Rate)**model.Years) for (yt,ut) in tup_list_2) for fc in model.fuel_cell_types)
            SV_Grid = model.Grid_Distance*model.Grid_Connection_Cost*model.Grid_Connection / ((1 + model.Discount_Rate)**(model.Years - model.Year_Grid_Connection))

        # Fuel cell: salvage value of the stack in place at the end, by its unused stack life
        # The stack bought last is only partly used when the project ends; its unused part is counted as
        # salvage value, like the other components. Example: project 20 years, stack lifetime 8: the stack
        # bought in year 16 is used in years 17-20, so 4 of its 8 years are left: 4/8 of the stack cost.
        SV_FC_Stack = 0                                                                      # Salvage value of the last stack, summed over the fuel cell types; SV_FC_1/2/3 above cover the rest of the SOFC
        for fc in model.fuel_cell_types:
            Stack_Lifetime = model.Fuel_Cell_Stack_Lifetime[fc]                              # Years between stack replacements
            Last_Stack_Year = ((model.Years-1)//Stack_Lifetime)*Stack_Lifetime               # Year the last stack was bought: the last multiple of the lifetime before the final year (16 in the example), or 0 if no new stack was bought (the first stack)
            Unused_Life = (Last_Stack_Year+Stack_Lifetime-model.Years)/Stack_Lifetime        # Part of its life left at the end: it lasts until Last_Stack_Year + lifetime, the project ends at Years. Example: (16+8-20)/8 = 4/8
            SV_FC_Stack += (model.Fuel_Cell_Nominal_Capacity[len(model.steps),fc]            # SOFC capacity in the last investment step [W], existing + new
                            *model.Fuel_Cell_Specific_Investment_Cost[fc]                    #   x SOFC investment cost [USD/W]
                            *model.Fuel_Cell_Stack_Replacement_Fraction[fc]                  #   x fraction of the investment cost that is the stack [-]
                            *Unused_Life                                                     #   x unused part of its life [-]
                            /((1+model.Discount_Rate)**model.Years))                         #   discounted from the end of the project, like the other salvage values

        if model.Model_Components == 0 or model.Model_Components == 2:
            return model.Salvage_Value == SV_Ren_1 + SV_Gen_1 + SV_Ren_2 + SV_Gen_2 + SV_Ren_3 + SV_Gen_3 + SV_Grid + model.Fuel_Cell_Connection*(SV_FC_1 + SV_FC_2 + SV_FC_3 + SV_FC_Stack)
        if model.Model_Components == 1:
            return model.Salvage_Value == SV_Ren_1 + SV_Ren_2 + SV_Ren_3 + SV_Grid + model.Fuel_Cell_Connection*(SV_FC_1 + SV_FC_2 + SV_FC_3 + SV_FC_Stack)
    
    def BESS_Capacity(model,ut): #Minimum battery capacity
        return model.Battery_Nominal_Capacity[1] >= model.Battery_capacity
    
    def GEN_Capacity(model,ut,g): #Minimum generator capacity
        return model.Generator_Nominal_Capacity[1,g] >= model.Generator_capacity[g]

    # Fuel cell: brownfield: installed capacity at least the existing fuel cell capacity
    def FC_Capacity(model,ut,fc): #Minimum fuel-cell capacity
        return model.Fuel_Cell_Nominal_Capacity[1,fc] >= model.Fuel_Cell_capacity[fc]
    
    def RES_Capacity(model,s,yt,ut,r,t): #Minimum RES energy production
        return model.RES_Energy_Production[s,yt,r,t] >= model.RES_Unit_Energy_Production[s,r,t]*model.RES_Inverter_Efficiency[r]*(model.RES_capacity[r] / model.RES_Nominal_Capacity[r])
    
    def Energy_balance(model,s,yt,ut,t): # Energy balance
        Foo = []
        for r in model.renewable_sources:
            Foo.append((s,yt,r,t))    
        Total_Renewable_Energy = sum(model.RES_Energy_Production[j] for j in Foo)    
        foo=[]
        for g in model.generator_types:
            foo.append((s,yt,g,t))    
        Total_Generator_Energy = sum(model.Generator_Energy_Production[i] for i in foo)
        # Fuel cell: its output is added as a supply in the energy balance
        foo_fc=[]
        for fc in model.fuel_cell_types:
            foo_fc.append((s,yt,fc,t))
        Total_Fuel_Cell_Energy = model.Fuel_Cell_Connection * sum(model.Fuel_Cell_Energy_Production[j] for j in foo_fc)
        if model.Grid_Connection == 1:
            En_From_Grid = model.Energy_From_Grid[s,yt,t]*model.Grid_Availability[s,yt,t]
            if model.Grid_Connection_Type == 0:
                En_To_Grid = model.Energy_To_Grid[s,yt,t]*model.Grid_Availability[s,yt,t]
            else: En_To_Grid = 0
        else:
            En_From_Grid = 0
            En_To_Grid = 0
        
        if model.Model_Components == 0:
            return model.Energy_Demand[s,yt,t] == (Total_Renewable_Energy 
                                                   + Total_Generator_Energy
                                                   + Total_Fuel_Cell_Energy
                                                   + En_From_Grid
                                                   - En_To_Grid 
                                                   - model.Battery_Inflow[s,yt,t] 
                                                   + model.Battery_Outflow[s,yt,t] 
                                                   + model.Lost_Load[s,yt,t]  
                                                   - model.Energy_Curtailment[s,yt,t] )     
        if model.Model_Components == 1:
            return model.Energy_Demand[s,yt,t] == (Total_Renewable_Energy 
                                                   + Total_Fuel_Cell_Energy
                                                   + En_From_Grid
                                                   - En_To_Grid 
                                                   - model.Battery_Inflow[s,yt,t] 
                                                   + model.Battery_Outflow[s,yt,t] 
                                                   + model.Lost_Load[s,yt,t]  
                                                   - model.Energy_Curtailment[s,yt,t] )    
        if model.Model_Components == 2:
            return model.Energy_Demand[s,yt,t] == (Total_Renewable_Energy 
                                                   + Total_Generator_Energy
                                                   + Total_Fuel_Cell_Energy
                                                   + En_From_Grid
                                                   - En_To_Grid 
                                                   + model.Lost_Load[s,yt,t]  
                                                   - model.Energy_Curtailment[s,yt,t] )    
    
    def Maximum_Energy_Curtailment(model,s,yt,ut,t):
        return model.Energy_Curtailment[s,yt,t] <= sum(
            model.RES_Energy_Production[s,yt,r,t] for r in model.renewable_sources
        )

    "Renewable Energy Sources constraints"
    def Renewable_Energy(model,s,yt,ut,r,t): # Energy output of the solar panels
        return model.RES_Energy_Production[s,yt,r,t] == model.RES_Unit_Energy_Production[s,r,t]*model.RES_Inverter_Efficiency[r]*model.RES_Units[ut,r]
    
    def Renewable_Energy_Penetration(model,ut):    
        upgrade_years_list = [1 for i in range(len(model.steps))]
        s_dur = model.Step_Duration
        for i in range(1, len(model.steps)): 
            upgrade_years_list[i] = upgrade_years_list[i-1] + s_dur
        yu_tuples_list = [0 for i in model.years]
        if model.Steps_Number == 1:
            for y in model.years:        
                yu_tuples_list[y-1] = (y, 1)
        else:    
            for y in model.years:        
                for i in range(len(upgrade_years_list)-1):
                    if y >= upgrade_years_list[i] and y < upgrade_years_list[i+1]:
                        yu_tuples_list[y-1] = (y, model.steps[i+1])            
                    elif y >= upgrade_years_list[-1]:
                        yu_tuples_list[y-1] = (y, len(model.steps))       
        years_list = []
        for i in yu_tuples_list:
            if i[1]==ut:
                years_list += [i[0]]            
        Foo=[]
        for s in range(1, model.Scenarios + 1):
            for y in years_list:
                for g in range(1, model.Generator_Types+1):
                    for t in range(1,model.Periods+1):
                        Foo.append((s,y,g,t))                        
        foo=[]
        for s in range(1, model.Scenarios + 1):
            for y in years_list:
                for r in range(1, model.RES_Sources+1):
                    for t in range(1,model.Periods+1):
                        foo.append((s,y,r,t))        
        goo=[]
        for s in range(1, model.Scenarios + 1):
            for y in years_list:
                    for t in range(1,model.Periods+1):
                        goo.append((s,y,t))
        # Fuel cell: its output counts as non-renewable energy in the minimum renewable penetration, could be changed to renewable if the fuel is biogas and this variable wants to be assessed.
        ffc=[]
        for s in range(1, model.Scenarios + 1):
            for y in years_list:
                for fc in range(1, model.Fuel_Cell_Types+1):
                    for t in range(1,model.Periods+1):
                        ffc.append((s,y,fc,t))
                        
        E_gen = sum(model.Generator_Energy_Production[s,y,g,t]*model.Scenario_Weight[s]
                    for s,y,g,t in Foo)
        E_ren = sum(model.RES_Energy_Production[s,y,r,t]*model.Scenario_Weight[s]
                    for s,y,r,t in foo)
        E_fc = model.Fuel_Cell_Connection * sum(model.Fuel_Cell_Energy_Production[s,y,fc,t]*model.Scenario_Weight[s]
                    for s,y,fc,t in ffc)
        if model.Grid_Connection == 1:
            E_From_Grid = sum(model.Energy_From_Grid[s,y,t]*model.Grid_Availability[s,y,t]*model.Scenario_Weight[s]
                    for s,y,t in goo)
        else: E_From_Grid = 0
 
        return  (1 - model.Renewable_Penetration)*E_ren >= model.Renewable_Penetration*(E_gen + E_From_Grid + E_fc)   
    
    def Renewables_Min_Step_Units(model,yt,ut,r):
        if ut > 1:
            return model.RES_Units[ut,r] >= model.RES_Units[ut-1,r]
        elif ut == 1:
            return model.RES_Units[ut,r] == model.RES_Units[ut,r]
        
    "Maximum land use constraint for Renewables"
    def Renewables_Max_Land_Use(model,ut):
        return  (sum((model.RES_existing_area[r] + (model.RES_Units[ut,r]*model.RES_Nominal_Capacity[r]*(model.RES_Specific_Area[r]/1000))) for r in model.renewable_sources)) <= model.Renewables_Total_Area
    
    "Battery Energy Storage constraints"
    def State_of_Charge(model,s,yt,ut,t): # State of Charge of the battery
        if t==1 and yt==1: # The state of charge (State_Of_Charge) for the period 0 is equal to the Battery size.
            return model.Battery_SOC[s,yt,t] == model.Battery_Nominal_Capacity[ut]*model.Battery_Initial_SOC - model.Battery_Outflow[s,yt,t]/model.Battery_Discharge_Battery_Efficiency + model.Battery_Inflow[s,yt,t]*model.Battery_Charge_Battery_Efficiency
        if t==1 and yt!=1:
            return model.Battery_SOC[s,yt,t] == model.Battery_SOC[s,yt-1,model.Periods] - model.Battery_Outflow[s,yt,t]/model.Battery_Discharge_Battery_Efficiency + model.Battery_Inflow[s,yt,t]*model.Battery_Charge_Battery_Efficiency
        else:  
            return model.Battery_SOC[s,yt,t] == model.Battery_SOC[s,yt,t-1] - model.Battery_Outflow[s,yt,t]/model.Battery_Discharge_Battery_Efficiency + model.Battery_Inflow[s,yt,t]*model.Battery_Charge_Battery_Efficiency    
    
    def Maximum_Charge(model,s,yt,ut,t): # Maximun state of charge of the Battery
        return model.Battery_SOC[s,yt,t] <= model.Battery_Nominal_Capacity[ut]
    
    def Minimum_Charge(model,s,yt,ut,t): # Minimun state of charge
        return model.Battery_SOC[s,yt,t] >= model.Battery_Nominal_Capacity[ut]*(1-model.Battery_Depth_of_Discharge)
    
    def Max_Power_Battery_Charge(model,ut): 
        return model.Battery_Maximum_Charge_Power[ut] == model.Battery_Nominal_Capacity[ut]/model.Maximum_Battery_Charge_Time
    
    def Max_Power_Battery_Discharge(model,ut):
        return model.Battery_Maximum_Discharge_Power[ut] == model.Battery_Nominal_Capacity[ut]/model.Maximum_Battery_Discharge_Time
    
    def Max_Bat_flow_in(model,s,yt,ut,t): # Minimun flow of energy for the charge fase
        return model.Battery_Inflow[s,yt,t] <= model.Battery_Maximum_Charge_Power[ut]*model.Delta_Time
    
    def Max_Bat_flow_out(model,s,yt,ut,t): # Minimun flow of energy for the discharge fase
        return model.Battery_Outflow[s,yt,t] <= model.Battery_Maximum_Discharge_Power[ut]*model.Delta_Time
    
    def Max_Bat_out(model,s,yt,ut,t):
        return model.Battery_Outflow[s,yt,t] <= model.Energy_Demand[s,yt,t]
        
    def Battery_Min_Capacity(model,ut):    
        return   model.Battery_Nominal_Capacity[ut] >= model.Battery_Min_Capacity[ut]
    
    def Battery_Min_Step_Capacity(model,yt,ut):    
        if ut > 1:
            return model.Battery_Nominal_Capacity[ut] >= model.Battery_Nominal_Capacity[ut-1]
        elif ut == 1:
            return model.Battery_Nominal_Capacity[ut] == model.Battery_Nominal_Capacity[ut]
    
    def Battery_Single_Flow_Discharge(model,s,yt,ut,t):
        return   model.Battery_Outflow[s,yt,t] <= model.Single_Flow_BESS[s,yt,t]*model.Battery_Maximum_Discharge_Power[ut]*model.Delta_Time
    
    def Battery_Single_Flow_Charge(model,s,yt,ut,t):
        return   model.Battery_Inflow[s,yt,t] <= (1-model.Single_Flow_BESS[s,yt,t])*model.Battery_Maximum_Charge_Power[ut]*model.Delta_Time
        
    "Diesel generator constraints"
    def Maximum_Generator_Energy_1(model,s,yt,ut,g,t): 
        return model.Generator_Energy_Production[s,yt,g,t] <= model.Generator_Nominal_Capacity[ut,g]*model.Delta_Time
    
    def Maximum_Generator_Energy_2(model,s,yt,ut,g,t): 
        return model.Generator_Energy_Production[s,yt,g,t] <= model.Energy_Demand[s,yt,t]*model.Delta_Time
    
    def Generator_Min_Step_Capacity(model,yt,ut,g):
        if ut > 1:
            return model.Generator_Nominal_Capacity[ut,g] >= model.Generator_Nominal_Capacity[ut-1,g]
        elif ut ==1:
            return model.Generator_Nominal_Capacity[ut,g] == model.Generator_Nominal_Capacity[ut,g]

    "Fuel cell constraints"
    # Fuel cell: output per hour <= installed capacity
    def Maximum_Fuel_Cell_Energy(model,s,yt,ut,fc,t): 
        return model.Fuel_Cell_Energy_Production[s,yt,fc,t] <= model.Fuel_Cell_Nominal_Capacity[ut,fc]*model.Delta_Time

    # Fuel cell: installed capacity cannot shrink from one investment step to the next, like the genset
    def Fuel_Cell_Min_Step_Capacity(model,yt,ut,fc):
        if ut > 1:
            return model.Fuel_Cell_Nominal_Capacity[ut,fc] >= model.Fuel_Cell_Nominal_Capacity[ut-1,fc]
        elif ut ==1:
            return model.Fuel_Cell_Nominal_Capacity[ut,fc] == model.Fuel_Cell_Nominal_Capacity[ut,fc]

    # Fuel cell: ramp-up limit: output may rise at most Ramp_Rate x installed capacity per hour
    def Fuel_Cell_Ramp_Up(model, s, yt, ut, fc, t):
        """SOFC ramp-up limit. Should always be active: Fuel_Cell_Ramp_Constraint = 0 exists
        only for validation of the model.

            E[t] - E[t-1] <= Fuel_Cell_Ramp_Rate * installed_capacity * Delta_Time

        E is the SOFC energy per time step [Wh]; with hourly time steps Fuel_Cell_Ramp_Rate is a fraction of the capacity per hour.

        The output may rise by at most Fuel_Cell_Ramp_Rate x the installed capacity per hour. The LP has
        no on/off modules, so there are no start-ups. The first hour of the project ramps up from zero,
        so the SOFC cannot be at full output in hour 1.
        """
        P = int(model.Periods())                                                             # number of hours in one year
        # Output in the previous hour (prev):
        if t == 1 and yt == 1:                                                               # first hour of the project:
            prev = 0                                                                         #   the SOFC starts from zero
        elif t == 1:                                                                         # first hour of a later year:
            prev = model.Fuel_Cell_Energy_Production[s, yt - 1, fc, P]                       #   last hour of the previous year
        else:                                                                                # any other hour:
            prev = model.Fuel_Cell_Energy_Production[s, yt, fc, t - 1]                       #   previous hour of this year
        # Ramp limit:
        return (model.Fuel_Cell_Energy_Production[s, yt, fc, t] - prev                       # rise in output from the previous hour [Wh]
                <= model.Fuel_Cell_Ramp_Rate[fc]                                             #   <= ramp rate
                * model.Fuel_Cell_Nominal_Capacity[ut, fc] * model.Delta_Time)               #   x installed capacity x time step [Wh]

    # Fuel cell: ramp-down limit: output may fall at most Ramp_Rate x installed capacity per hour
    def Fuel_Cell_Ramp_Down(model, s, yt, ut, fc, t):
        """SOFC ramp-down limit. Should always be active: Fuel_Cell_Ramp_Constraint = 0 exists
        only for validation of the model.

            E[t-1] - E[t] <= Fuel_Cell_Ramp_Rate * installed_capacity * Delta_Time

        E is the SOFC energy per time step [Wh]; with hourly time steps Fuel_Cell_Ramp_Rate is a fraction of the capacity per hour.

        The output may fall by at most Fuel_Cell_Ramp_Rate x the installed capacity per hour. The LP has
        no on/off modules, so there are no shutdowns. The first hour of the project is skipped, as there
        is no previous hour.
        """
        P = int(model.Periods())                                                             # number of hours in one year
        # Output in the previous hour (prev):
        if t == 1 and yt == 1:                                                               # first hour of the project:
            return Constraint.Skip                                                           #   no previous hour, so no constraint
        elif t == 1:                                                                         # first hour of a later year:
            prev = model.Fuel_Cell_Energy_Production[s, yt - 1, fc, P]                       #   last hour of the previous year
        else:                                                                                # any other hour:
            prev = model.Fuel_Cell_Energy_Production[s, yt, fc, t - 1]                       #   previous hour of this year
        # Ramp limit:
        return (prev - model.Fuel_Cell_Energy_Production[s, yt, fc, t]                       # fall in output from the previous hour [Wh]
                <= model.Fuel_Cell_Ramp_Rate[fc]                                             #   <= ramp rate
                * model.Fuel_Cell_Nominal_Capacity[ut, fc] * model.Delta_Time)               #   x installed capacity x time step [Wh]

    # Islanding back-up (new): during a grid outage a grid-forming source (genset, battery; off-grid also the fuel cell) covers a share of demand
    def Islanding_Generator_Backup(model, s, yt, ut, t):
        """Islanding back-up: during a grid outage, grid-forming components must supply at least a
        minimum share of the demand (only built when Islanding_Backup_Constraint == 1).

            grid_forming_supply[t] >= Islanding_Backup_Share * Demand[t]

        Hours in which there is no outage (Grid_Availability = 1) are skipped. Which components
        count as grid_forming_supply depends on Model_Components: genset output and battery discharge (0),
        battery discharge only (1) or genset output only (2).

        PV and wind are grid-following and never count: they can only supply the rest of the demand,
        next to a grid-forming source. The SOFC depends on the grid connection:
        - With a grid connection (Grid_Connection = 1) it is assumed to have a grid-following inverter that follows the grid-forming components, which have to fulfil the islanding backup share.
        - Off-grid (Grid_Connection = 0) Grid_Availability is 0 in every hour, so the islanding backup share applies in
          every hour. There the SOFC is assumed to have a grid-forming inverter and counts as grid-forming supply.
        """
        if model.Grid_Availability[s, yt, t] != 0:                                         # grid available in this hour: no islanding,
            return Constraint.Skip                                                         # no constraint applied for this hour
        Min_Islanding_Energy = model.Islanding_Backup_Share * model.Energy_Demand[s, yt, t] # energy the grid-forming sources must supply at least in this hour [Wh]
        grid_forming_sofc_supply = 0                                                       # SOFC counts only off-grid (with a grid connection it follows the grid)
        if model.Grid_Connection == 0 and model.Fuel_Cell_Connection == 1:                 # off-grid with an SOFC; without an SOFC its output variable is free, so it must not count
            grid_forming_sofc_supply = sum(model.Fuel_Cell_Energy_Production[s, yt, fc, t] for fc in model.fuel_cell_types) #   total SOFC output in this hour [Wh]
        if model.Model_Components == 1:                                                    # batteries only (no genset):
            return model.Battery_Outflow[s, yt, t] + grid_forming_sofc_supply >= Min_Islanding_Energy #   battery discharge + SOFC must cover the share
        grid_forming_gen_supply = sum(model.Generator_Energy_Production[s, yt, g, t] for g in model.generator_types) # total genset output in this hour [Wh]
        if model.Model_Components == 0:                                                    # batteries and gensets:
            return grid_forming_gen_supply + model.Battery_Outflow[s, yt, t] + grid_forming_sofc_supply >= Min_Islanding_Energy #   genset + battery discharge + SOFC must cover the share
        return grid_forming_gen_supply + grid_forming_sofc_supply >= Min_Islanding_Energy  # gensets only (Model_Components = 2): genset + SOFC must cover the share

    "Lost load constraints"
    def Maximum_Lost_Load(model,s,yt): # Maximum admittable lost load
        return model.Lost_Load_Fraction >= (sum(model.Lost_Load[s,yt,t] for t in model.periods)/sum(model.Energy_Demand[s,yt,t] for t in model.periods))
    
    "Emission constraints"
    def RES_emission(model): #LCA emissions of RES
        upgrade_years_list = [1 for i in range(len(model.steps))]
        s_dur = model.Step_Duration 
        for i in range(1, len(model.steps)): 
            upgrade_years_list[i] = upgrade_years_list[i-1] + s_dur  
        yu_tuples_list = [[] for i in model.years]  
        for y in model.years:      
            for i in range(len(upgrade_years_list)-1):
                if y >= upgrade_years_list[i] and y < upgrade_years_list[i+1]:
                    yu_tuples_list[y-1] = (y, model.steps[i+1])          
                elif y >= upgrade_years_list[-1]:
                    yu_tuples_list[y-1] = (y, len(model.steps))            
        tup_list = [[] for i in range(len(model.steps)-1)]  
        for i in range(0, len(model.steps) - 1):
            tup_list[i] = yu_tuples_list[model.Step_Duration*i + model.Step_Duration]
            
        return model.RES_emission == sum(model.RES_unit_CO2_emission[r]*((model.RES_Units[1,r]*model.RES_Nominal_Capacity[r])-model.RES_capacity[r])/1e3 for r in model.renewable_sources)+sum(sum(model.RES_unit_CO2_emission[r]*(model.RES_Units[ut,r]-model.RES_Units[ut-1,r])*model.RES_Nominal_Capacity[r]/1e3 for (yt,ut) in tup_list) for r in model.renewable_sources)
    
    def GEN_emission(model): #LCA emissions of generator
        upgrade_years_list = [1 for i in range(len(model.steps))]
        s_dur = model.Step_Duration 
        for i in range(1, len(model.steps)): 
            upgrade_years_list[i] = upgrade_years_list[i-1] + s_dur  
        yu_tuples_list = [[] for i in model.years]  
        for y in model.years:      
            for i in range(len(upgrade_years_list)-1):
                if y >= upgrade_years_list[i] and y < upgrade_years_list[i+1]:
                    yu_tuples_list[y-1] = (y, model.steps[i+1])          
                elif y >= upgrade_years_list[-1]:
                    yu_tuples_list[y-1] = (y, len(model.steps))            
        tup_list = [[] for i in range(len(model.steps)-1)]  
        for i in range(0, len(model.steps) - 1):
            tup_list[i] = yu_tuples_list[model.Step_Duration*i + model.Step_Duration]
            
        return model.GEN_emission == sum((model.Generator_Nominal_Capacity[1,g]-model.Generator_capacity[g])/1e3*model.GEN_unit_CO2_emission[g] for g in model.generator_types)+sum(sum((model.Generator_Nominal_Capacity[ut,g]-model.Generator_Nominal_Capacity[ut-1,g])/1e3*model.GEN_unit_CO2_emission[g] for (yt,ut) in tup_list) for g in model.generator_types)
    
    def FUEL_emission(model,s,yt,ut,g,t): #Emissions from fuel consumption
        return model.FUEL_emission[s,yt,g,t] == model.Generator_Energy_Production[s,yt,g,t]/model.Fuel_LHV[g]/model.Generator_Efficiency[g]*model.FUEL_unit_CO2_emission[g] 
    
    def GRID_emission(model, s, y, t):
        if y >= model.Year_Grid_Connection:
            return model.GRID_emission[s,y,t] == model.Energy_From_Grid[s,y,t] * model.National_Grid_Specific_CO2_emissions/1e3
        else:
            return model.GRID_emission[s, y, t] == 0
    
    def BESS_emission(model): #LCA emissions of generator
        upgrade_years_list = [1 for i in range(len(model.steps))]
        s_dur = model.Step_Duration 
        for i in range(1, len(model.steps)): 
            upgrade_years_list[i] = upgrade_years_list[i-1] + s_dur  
        yu_tuples_list = [[] for i in model.years]  
        for y in model.years:      
            for i in range(len(upgrade_years_list)-1):
                if y >= upgrade_years_list[i] and y < upgrade_years_list[i+1]:
                    yu_tuples_list[y-1] = (y, model.steps[i+1])          
                elif y >= upgrade_years_list[-1]:
                    yu_tuples_list[y-1] = (y, len(model.steps))            
        tup_list = [[] for i in range(len(model.steps)-1)]  
        for i in range(0, len(model.steps) - 1):
            tup_list[i] = yu_tuples_list[model.Step_Duration*i + model.Step_Duration]
            
        return model.BESS_emission == (model.Battery_Nominal_Capacity[1]-model.Battery_capacity)/1e3*model.BESS_unit_CO2_emission+sum((model.Battery_Nominal_Capacity[ut]-model.Battery_Nominal_Capacity[ut-1])/1e3*model.BESS_unit_CO2_emission for (yt,ut) in tup_list)
        
    def Scenario_FUEL_emission(model,s): 
        return model.Scenario_FUEL_emission[s] == sum(sum(sum(model.Generator_Energy_Production[s,y,g,t]/model.Fuel_LHV[g]/model.Generator_Efficiency[g]*model.FUEL_unit_CO2_emission[g]  for t in model.periods) for y in model.years) for g in model.generator_types) 
    
    def Scenario_GRID_emission(model, s):
        Total_Grid_Emission = 0
        for y in range(1, model.Years + 1):
            if y >= model.Year_Grid_Connection:
                Total_Grid_Emission += sum(model.Energy_From_Grid[s, y, t] * model.National_Grid_Specific_CO2_emissions / 1e3 for t in model.periods)
        return model.Scenario_GRID_emission[s] == Total_Grid_Emission
    
    "Grid constraints"  
    def Maximum_Power_From_Grid(model,s,y,t):
        if y < model.Year_Grid_Connection or model.Grid_Availability[s, y, t] == 0:
            return model.Energy_From_Grid[s,y,t] == 0
        else:
            return model.Energy_From_Grid[s,y,t] <= model.Maximum_Grid_Power*1000*model.Delta_Time
    
    def Maximum_Power_To_Grid(model,s,y,t):
        if y < model.Year_Grid_Connection or model.Grid_Connection_Type == 1 or model.Grid_Availability[s, y, t] == 0:
            return model.Energy_To_Grid[s, y, t] == 0
        elif model.Grid_Connection_Type == 0:
            return model.Energy_To_Grid[s, y, t] <= model.Maximum_Grid_Power*1000*model.Delta_Time
        
    def Single_Flow_Energy_To_Grid(model,s,yt,ut,t):
        return model.Energy_To_Grid[s,yt,t] <= model.Single_Flow_Grid[s,yt,t]*model.Large_Constant
        
    def Single_Flow_Energy_From_Grid(model,s,yt,ut,t):
        return model.Energy_From_Grid[s,yt,t] <= (1-model.Single_Flow_Grid[s,yt,t])*model.Large_Constant   


#########################################################################################################################################################################################################
############################################### MILP FORMULATION ########################################################################################################################################
#########################################################################################################################################################################################################

     
#%% 

# --- Greenfield ---

class Constraints_Greenfield_Milp():
    current_directory = os.path.dirname(os.path.abspath(__file__))
    inputs_directory = os.path.join(current_directory, '..', 'Inputs')
    data_file_path = os.path.join(inputs_directory, 'Parameters.dat')
    Data_import = open(data_file_path).readlines()
    for i in range(len(Data_import)):
     if "param: Generator_Partial_Load" in Data_import[i]:      
        Generator_Partial_Load = int((re.findall('\d+',Data_import[i])[0]))
     if "param: Fuel_Specific_Cost_Calculation" in Data_import[i]:      
            Fuel_Specific_Cost_Calculation = int((re.findall('\d+',Data_import[i])[0]))

        
    "Objective function"
    def Net_Present_Cost_Obj(model): 
        return (sum(model.Scenario_Net_Present_Cost[s]*model.Scenario_Weight[s] for s in model.scenarios))
    
    def CO2_emission_Obj(model):
        return (sum(model.Scenario_CO2_emission[s]*model.Scenario_Weight[s] for s in model.scenarios))
    
    def Total_Variable_Cost_Obj(model):
        return (sum(model.Total_Scenario_Variable_Cost_NonAct[s]*model.Scenario_Weight[s] for s in model.scenarios))
    
    
    "Net Present Cost"
    def Net_Present_Cost(model):   
        return model.Net_Present_Cost == (sum(model.Scenario_Net_Present_Cost[s]*model.Scenario_Weight[s] for s in model.scenarios))
    
    # def Scenario_Net_Present_Cost(model,s): 
    #     foo = []
    #     for g in range(1,model.Generator_Types+1):
    #             foo.append((s,g))            
    #     Fuel_Cost = sum(model.Total_Fuel_Cost_Act[s,g] for s,g in foo)    
    #     return model.Scenario_Net_Present_Cost[s] == (model.Investment_Cost + model.Operation_Maintenance_Cost_Act + model.Battery_Replacement_Cost_Act[s] 
    #             + model.Scenario_Lost_Load_Cost_Act[s] + Fuel_Cost - model.Salvage_Value)   
    def Total_Variable_Cost(model):
        return model.Total_Variable_Cost == (sum(model.Total_Scenario_Variable_Cost_NonAct[s]*model.Scenario_Weight[s] for s in model.scenarios))
    
    def Scenario_Net_Present_Cost(model,s): 
        return model.Scenario_Net_Present_Cost[s] == (model.Investment_Cost + model.Total_Scenario_Variable_Cost_Act[s] - model.Salvage_Value)   
    
    def CO2_emission(model):
        return model.CO2_emission == (sum(model.Scenario_CO2_emission[s]*model.Scenario_Weight[s] for s in model.scenarios))
    
    def Scenario_CO2_emission(model,s):
        if model.Grid_Connection == 1:
            if model.Model_Components == 0:
                return model.Scenario_CO2_emission[s] ==  (model.RES_emission + model.GEN_emission + model.BESS_emission + model.Scenario_FUEL_emission[s] + model.Scenario_GRID_emission[s])
            if model.Model_Components == 1:
                return model.Scenario_CO2_emission[s] ==  (model.RES_emission + model.BESS_emission + model.Scenario_GRID_emission[s])
            if model.Model_Components == 2:
                return model.Scenario_CO2_emission[s] ==  (model.RES_emission + model.GEN_emission + model.Scenario_FUEL_emission[s] + model.Scenario_GRID_emission[s])
        else:
            if model.Model_Components == 0:
                return model.Scenario_CO2_emission[s] ==  (model.RES_emission + model.GEN_emission + model.BESS_emission + model.Scenario_FUEL_emission[s])
            if model.Model_Components == 1:
                return model.Scenario_CO2_emission[s] ==  (model.RES_emission + model.BESS_emission)
            if model.Model_Components == 2:
                return model.Scenario_CO2_emission[s] ==  (model.RES_emission + model.GEN_emission + model.Scenario_FUEL_emission[s])
    
    "Investment cost"
    def Investment_Cost(model):  
        upgrade_years_list = [1 for i in range(len(model.steps))]
        s_dur = model.Step_Duration 
        for i in range(1, len(model.steps)): 
            upgrade_years_list[i] = upgrade_years_list[i-1] + s_dur  
        yu_tuples_list = [[] for i in model.years]  
        for y in model.years:      
            for i in range(len(upgrade_years_list)-1):
                if y >= upgrade_years_list[i] and y < upgrade_years_list[i+1]:
                    yu_tuples_list[y-1] = (y, model.steps[i+1])          
                elif y >= upgrade_years_list[-1]:
                    yu_tuples_list[y-1] = (y, len(model.steps))            
        tup_list = [[] for i in range(len(model.steps)-1)]  
        for i in range(0, len(model.steps) - 1):
            tup_list[i] = yu_tuples_list[model.Step_Duration*i + model.Step_Duration]      
      
        Inv_Ren = sum((model.RES_Units_milp[1,r]*model.RES_Nominal_Capacity[r]*model.RES_Specific_Investment_Cost[r])
                        + sum((((model.RES_Units_milp[ut,r] - model.RES_Units_milp[ut-1,r])*model.RES_Nominal_Capacity[r]*model.RES_Specific_Investment_Cost[r]))/((1+model.Discount_Rate)**(yt-1))
                        for (yt,ut) in tup_list) for r in model.renewable_sources)
        Inv_Gen = sum(((model.Generator_Units[1,g]*model.Generator_Nominal_Capacity_milp[g])*model.Generator_Specific_Investment_Cost[g])
                        + sum(((((model.Generator_Units[ut,g]*model.Generator_Nominal_Capacity_milp[g]) - (model.Generator_Units[ut-1,g]*model.Generator_Nominal_Capacity_milp[g]))*model.Generator_Specific_Investment_Cost[g]))/((1+model.Discount_Rate)**(yt-1))
                        for (yt,ut) in tup_list) for g in model.generator_types)
        Inv_Bat = ((model.Battery_Units[1]*model.Battery_Nominal_Capacity_milp*model.Battery_Specific_Investment_Cost)
                        + sum((((model.Battery_Units[ut] - model.Battery_Units[ut-1])*model.Battery_Nominal_Capacity_milp*model.Battery_Specific_Investment_Cost))/((1+model.Discount_Rate)**(yt-1))
                        for (yt,ut) in tup_list)) 
        # Fuel cell: investment cost like the other components: modules x module size, step 1 plus the discounted upgrades. x Fuel_Cell_Connection, so 0 without a fuel cell
        Inv_FC = model.Fuel_Cell_Connection * sum((model.Fuel_Cell_Units[1,fc]*model.Fuel_Cell_Nominal_Capacity_milp[fc]*model.Fuel_Cell_Specific_Investment_Cost[fc])
                        + sum((((model.Fuel_Cell_Units[ut,fc] - model.Fuel_Cell_Units[ut-1,fc])*model.Fuel_Cell_Nominal_Capacity_milp[fc]*model.Fuel_Cell_Specific_Investment_Cost[fc]))/((1+model.Discount_Rate)**(yt-1))
                        for (yt,ut) in tup_list) for fc in model.fuel_cell_types)
        Inv_Grid = 0
        for y in model.years:
            if y >= model.Year_Grid_Connection:
                Inv_Grid += (model.Grid_Connection_Cost * model.Grid_Distance)/((1+model.Discount_Rate)**(y-1)) 
        
        if model.Model_Components == 0:
            investment_cost = Inv_Ren + Inv_Gen + Inv_Bat + Inv_FC
            if model.Grid_Connection: investment_cost += Inv_Grid
            return model.Investment_Cost == investment_cost 
        if model.Model_Components == 1:
            investment_cost = Inv_Ren + Inv_Bat + Inv_FC
            if model.Grid_Connection: investment_cost += Inv_Grid
            return model.Investment_Cost == investment_cost      
        if model.Model_Components == 2:
            investment_cost = Inv_Ren + Inv_Gen + Inv_FC
            if model.Grid_Connection: investment_cost += Inv_Grid
            return model.Investment_Cost == investment_cost  

    def Investment_Cost_Limit(model):
        return model.Investment_Cost <= model.Investment_Cost_Limit
       
    "Fixed O&M costs"
    def Operation_Maintenance_Cost_Act(model):
        OyM_Ren = sum(sum((model.RES_Units_milp[ut,r]*model.RES_Nominal_Capacity[r]*model.RES_Specific_Investment_Cost[r]*model.RES_Specific_OM_Cost[r])/((
                        1+model.Discount_Rate)**yt)for (yt,ut) in model.years_steps)for r in model.renewable_sources)
        OyM_Gen = sum(sum(((model.Generator_Units[ut,g]*model.Generator_Nominal_Capacity_milp[g])*model.Generator_Specific_Investment_Cost[g]*model.Generator_Specific_OM_Cost[g])/((
                        1+model.Discount_Rate)**yt)for (yt,ut) in model.years_steps)for g in model.generator_types)
        OyM_Bat = sum((model.Battery_Units[ut]*model.Battery_Nominal_Capacity_milp*model.Battery_Specific_Investment_Cost*model.Battery_Specific_OM_Cost)/((
                        1+model.Discount_Rate)**yt)for (yt,ut) in model.years_steps)
        # Fuel cell: yearly O&M = installed capacity x investment cost x O&M fraction, like the genset
        OyM_FC = model.Fuel_Cell_Connection * sum(sum((model.Fuel_Cell_Units[ut,fc]*model.Fuel_Cell_Nominal_Capacity_milp[fc]*model.Fuel_Cell_Specific_Investment_Cost[fc]*model.Fuel_Cell_Specific_OM_Cost[fc])/((
                        1+model.Discount_Rate)**yt) for (yt,ut) in model.years_steps) for fc in model.fuel_cell_types)
        OyM_Grid = 0
        for y in model.years:
            if y >= model.Year_Grid_Connection:
                OyM_Grid += (model.Grid_Connection_Cost * model.Grid_Distance * model.Grid_Maintenance_Cost)/((1+model.Discount_Rate)**(y)) 
        
        if model.Model_Components == 0:
            cost = OyM_Ren + OyM_Gen + OyM_Bat + OyM_FC
            if model.Grid_Connection: cost += OyM_Grid
            return model.Operation_Maintenance_Cost_Act == cost
        if model.Model_Components == 1:
            cost = OyM_Ren + OyM_Bat + OyM_FC
            if model.Grid_Connection: cost += OyM_Grid
            return model.Operation_Maintenance_Cost_Act == cost
        if model.Model_Components == 2:
            cost = OyM_Ren + OyM_Gen + OyM_FC
            if model.Grid_Connection: cost += OyM_Grid
            return model.Operation_Maintenance_Cost_Act == cost 

    
    def Operation_Maintenance_Cost_NonAct(model):
        OyM_Ren = sum(sum((model.RES_Units_milp[ut,r]*model.RES_Nominal_Capacity[r]*model.RES_Specific_Investment_Cost[r]*model.RES_Specific_OM_Cost[r])
                        for (yt,ut) in model.years_steps)for r in model.renewable_sources)
        OyM_Gen = sum(sum(((model.Generator_Units[ut,g]*model.Generator_Nominal_Capacity_milp[g])*model.Generator_Specific_Investment_Cost[g]*model.Generator_Specific_OM_Cost[g])
                        for (yt,ut) in model.years_steps)for g in model.generator_types)
        OyM_Bat = sum((model.Battery_Units[ut]*model.Battery_Nominal_Capacity_milp*model.Battery_Specific_Investment_Cost*model.Battery_Specific_OM_Cost)
                        for (yt,ut) in model.years_steps)
        # Fuel cell: yearly O&M = installed capacity x investment cost x O&M fraction, like the genset
        OyM_FC = model.Fuel_Cell_Connection * sum(sum(model.Fuel_Cell_Units[ut,fc]*model.Fuel_Cell_Nominal_Capacity_milp[fc]*model.Fuel_Cell_Specific_Investment_Cost[fc]*model.Fuel_Cell_Specific_OM_Cost[fc]
                        for (yt,ut) in model.years_steps) for fc in model.fuel_cell_types)
        OyM_Grid = 0
        for y in model.years:
            if y >= model.Year_Grid_Connection:
                OyM_Grid += (model.Grid_Connection_Cost * model.Grid_Distance * model.Grid_Maintenance_Cost)
        
        
        if model.Model_Components == 0:
            cost = OyM_Ren + OyM_Gen + OyM_Bat + OyM_FC
            if model.Grid_Connection: cost += OyM_Grid
            return model.Operation_Maintenance_Cost_NonAct == cost 
        if model.Model_Components == 1:
            cost = OyM_Ren + OyM_Bat + OyM_FC
            if model.Grid_Connection: cost += OyM_Grid
            return model.Operation_Maintenance_Cost_NonAct == cost 
        if model.Model_Components == 2:
            cost = OyM_Ren + OyM_Gen + OyM_FC
            if model.Grid_Connection: cost += OyM_Grid
            return model.Operation_Maintenance_Cost_NonAct == cost  

    "Variable costs"
    def Total_Variable_Cost_Act(model):
        return model.Total_Variable_Cost_Act == (sum(model.Total_Scenario_Variable_Cost_Act[s]*model.Scenario_Weight[s] for s in model.scenarios))
    
    def Scenario_Variable_Cost_Act(model, s):
        foo = []
        for g in range(1,model.Generator_Types+1):
                foo.append((s,g))   
        Fuel_Cost = sum(model.Total_Fuel_Cost_Act[s,g] for s,g in foo)   
        # Fuel cell: biogas and start-up cost; added below to the variable cost together with the stack replacement cost (FC_Replacement_Cost)
        Fuel_Cell_Fuel_Cost = model.Fuel_Cell_Connection * sum(model.Fuel_Cell_Total_Fuel_Cost_Act[s,fc] for fc in model.fuel_cell_types)
        if model.Grid_Connection == 1:
            Electricity_Cost = model.Total_Electricity_Cost_Act[s] 
            if model.Grid_Connection_Type == 0:
                Electricity_Revenues = model.Total_Revenues_Act[s]
            else: Electricity_Revenues = 0
        else:
            Electricity_Cost = 0
            Electricity_Revenues = 0
        
        if model.Model_Components == 0:
            return model.Total_Scenario_Variable_Cost_Act[s] == model.Operation_Maintenance_Cost_Act + model.Battery_Replacement_Cost_Act[s] + model.Fuel_Cell_Connection*model.FC_Replacement_Cost_Act + model.Scenario_Lost_Load_Cost_Act[s] + Fuel_Cost + Fuel_Cell_Fuel_Cost + Electricity_Cost - Electricity_Revenues
        if model.Model_Components == 1:
            return model.Total_Scenario_Variable_Cost_Act[s] == model.Operation_Maintenance_Cost_Act + model.Battery_Replacement_Cost_Act[s] + model.Fuel_Cell_Connection*model.FC_Replacement_Cost_Act + model.Scenario_Lost_Load_Cost_Act[s] + Fuel_Cell_Fuel_Cost + Electricity_Cost - Electricity_Revenues
        if model.Model_Components == 2:
            return model.Total_Scenario_Variable_Cost_Act[s] == model.Operation_Maintenance_Cost_Act + model.Fuel_Cell_Connection*model.FC_Replacement_Cost_Act + model.Scenario_Lost_Load_Cost_Act[s] + Fuel_Cost + Fuel_Cell_Fuel_Cost + Electricity_Cost - Electricity_Revenues
    
    def Scenario_Variable_Cost_NonAct(model, s): 
        foo = []
        for g in range(1,model.Generator_Types+1):
            foo.append((s,g))   
        Fuel_Cost = sum(model.Total_Fuel_Cost_NonAct[s,g] for s,g in foo)  
        # Fuel cell: biogas and start-up cost; added below to the variable cost together with the stack replacement cost (FC_Replacement_Cost)
        Fuel_Cell_Fuel_Cost = model.Fuel_Cell_Connection * sum(model.Fuel_Cell_Total_Fuel_Cost_NonAct[s,fc] for fc in model.fuel_cell_types)
        if model.Grid_Connection == 1:
            Electricity_Cost = model.Total_Electricity_Cost_NonAct[s] 
            if model.Grid_Connection_Type == 0:
                Electricity_Revenues = model.Total_Revenues_NonAct[s]
            else: Electricity_Revenues = 0
        else:
            Electricity_Cost = 0
            Electricity_Revenues = 0
        
        if model.Model_Components == 0:
            return model.Total_Scenario_Variable_Cost_NonAct[s] == model.Operation_Maintenance_Cost_NonAct + model.Battery_Replacement_Cost_NonAct[s] + model.Fuel_Cell_Connection*model.FC_Replacement_Cost_NonAct + model.Scenario_Lost_Load_Cost_NonAct[s] + Fuel_Cost + Fuel_Cell_Fuel_Cost + Electricity_Cost - Electricity_Revenues
        if model.Model_Components == 1:
            return model.Total_Scenario_Variable_Cost_NonAct[s] == model.Operation_Maintenance_Cost_NonAct + model.Battery_Replacement_Cost_NonAct[s] + model.Fuel_Cell_Connection*model.FC_Replacement_Cost_NonAct + model.Scenario_Lost_Load_Cost_NonAct[s] + Fuel_Cell_Fuel_Cost + Electricity_Cost - Electricity_Revenues
        if model.Model_Components == 2:
            return model.Total_Scenario_Variable_Cost_NonAct[s] == model.Operation_Maintenance_Cost_NonAct + model.Fuel_Cell_Connection*model.FC_Replacement_Cost_NonAct + model.Scenario_Lost_Load_Cost_NonAct[s] + Fuel_Cost + Fuel_Cell_Fuel_Cost + Electricity_Cost - Electricity_Revenues
    
    def Scenario_Lost_Load_Cost_Act(model,s):    
        Cost_Lost_Load = 0         
        for y in range(1, model.Years +1):
            Num = sum(model.Lost_Load[s,y,t]*model.Lost_Load_Specific_Cost for t in model.periods)
            Cost_Lost_Load += Num/((1+model.Discount_Rate)**y)
        return  model.Scenario_Lost_Load_Cost_Act[s] == Cost_Lost_Load
    
    def Scenario_Lost_Load_Cost_NonAct(model,s):
        Cost_Lost_Load = 0         
        for y in range(1, model.Years +1):
            Num = sum(model.Lost_Load[s,y,t]*model.Lost_Load_Specific_Cost for t in model.periods)
            Cost_Lost_Load += Num
        return  model.Scenario_Lost_Load_Cost_NonAct[s] == Cost_Lost_Load
    
    if Generator_Partial_Load == 1 and Fuel_Specific_Cost_Calculation == 0:
     "Partial Load Effect"
     def Total_Fuel_Cost_Act(model,s,g):
        Fuel_Cost_Tot = 0
        for y in range(1, model.Years +1):
            Num = sum(((model.Generator_Full[s,y,g,t]*model.Generator_Nominal_Capacity_milp[g]*model.Generator_Marginal_Cost_1[g])+(model.Generator_Marginal_Cost_milp_1[g]*model.Generator_Energy_Partial[s,y,g,t])+(model.Generator_Partial[s,y,g,t]*model.Generator_Start_Cost_1[g])) for t in model.periods)
            Fuel_Cost_Tot += Num/((1+model.Discount_Rate)**y)
        return model.Total_Fuel_Cost_Act[s,g] == Fuel_Cost_Tot
       
     def Total_Fuel_Cost_NonAct(model,s,g):
        Fuel_Cost_Tot = 0
        for y in range(1, model.Years +1):
            Num = sum(((model.Generator_Full[s,y,g,t]*model.Generator_Nominal_Capacity_milp[g]*model.Generator_Marginal_Cost_1[g])+(model.Generator_Marginal_Cost_milp_1[g]*model.Generator_Energy_Partial[s,y,g,t])+(model.Generator_Partial[s,y,g,t]*model.Generator_Start_Cost_1[g])) for t in model.periods)
            Fuel_Cost_Tot += Num
        return model.Total_Fuel_Cost_NonAct[s,g] == Fuel_Cost_Tot
    elif Generator_Partial_Load == 1 and Fuel_Specific_Cost_Calculation == 1:
     def Total_Fuel_Cost_Act(model,s,g):
        Fuel_Cost_Tot = 0
        for y in range(1, model.Years +1):
            Num = sum(((model.Generator_Full[s,y,g,t]*model.Generator_Nominal_Capacity_milp[g]*model.Generator_Marginal_Cost[g,y])+(model.Generator_Marginal_Cost_milp[g,y]*model.Generator_Energy_Partial[s,y,g,t])+(model.Generator_Partial[s,y,g,t]*model.Generator_Start_Cost[g,y])) for t in model.periods)
            Fuel_Cost_Tot += Num/((1+model.Discount_Rate)**y)
        return model.Total_Fuel_Cost_Act[s,g] == Fuel_Cost_Tot
       
     def Total_Fuel_Cost_NonAct(model,s,g):
        Fuel_Cost_Tot = 0
        for y in range(1, model.Years +1):
            Num = sum(((model.Generator_Full[s,y,g,t]*model.Generator_Nominal_Capacity_milp[g]*model.Generator_Marginal_Cost[g,y])+(model.Generator_Marginal_Cost_milp[g,y]*model.Generator_Energy_Partial[s,y,g,t])+(model.Generator_Partial[s,y,g,t]*model.Generator_Start_Cost[g,y])) for t in model.periods)
            Fuel_Cost_Tot += Num
        return model.Total_Fuel_Cost_NonAct[s,g] == Fuel_Cost_Tot
    elif Generator_Partial_Load == 0 and Fuel_Specific_Cost_Calculation == 0:
     def Total_Fuel_Cost_Act(model,s,g):
        Fuel_Cost_Tot = 0
        for y in range(1, model.Years +1):
            Num = sum(model.Generator_Energy_Total[s,y,g,t]*model.Generator_Marginal_Cost_1[g] for t in model.periods)
            Fuel_Cost_Tot += Num/((1+model.Discount_Rate)**y)
        return model.Total_Fuel_Cost_Act[s,g] == Fuel_Cost_Tot
       
     def Total_Fuel_Cost_NonAct(model,s,g):
        Fuel_Cost_Tot = 0
        for y in range(1, model.Years +1):
            Num = sum(model.Generator_Energy_Total[s,y,g,t]*model.Generator_Marginal_Cost_1[g] for t in model.periods)
            Fuel_Cost_Tot += Num
        return model.Total_Fuel_Cost_NonAct[s,g] == Fuel_Cost_Tot
    elif Generator_Partial_Load == 0 and Fuel_Specific_Cost_Calculation == 1:
     def Total_Fuel_Cost_Act(model,s,g):
        Fuel_Cost_Tot = 0
        for y in range(1, model.Years +1):
            Num = sum(model.Generator_Energy_Total[s,y,g,t]*model.Generator_Marginal_Cost[g,y] for t in model.periods)
            Fuel_Cost_Tot += Num/((1+model.Discount_Rate)**y)
        return model.Total_Fuel_Cost_Act[s,g] == Fuel_Cost_Tot
       
     def Total_Fuel_Cost_NonAct(model,s,g):
        Fuel_Cost_Tot = 0
        for y in range(1, model.Years +1):
            Num = sum(model.Generator_Energy_Total[s,y,g,t]*model.Generator_Marginal_Cost[g,y] for t in model.periods)
            Fuel_Cost_Tot += Num
        return model.Total_Fuel_Cost_NonAct[s,g] == Fuel_Cost_Tot

    # Fuel cell: discounted biogas cost = energy / (LHV x efficiency) x biogas price; with unit commitment plus heat-up biogas and start cost per module start
    def Total_Fuel_Cell_Fuel_Cost_Act(model,s,fc):
        Fuel_Cost_Tot = 0
        for y in range(1, model.Years + 1):
            # Fuel_Cell_Fuel_Specific_Start_Cost and Fuel_Cell_Fuel_LHV are both per m3 of raw biogas, so the
            # volumes below are m3 biogas and the biogas price is used directly.
            fuel_price = (model.Fuel_Cell_Fuel_Specific_Start_Cost[fc]
                          * ((1 + model.Fuel_Cell_Fuel_Specific_Cost_Rate[fc])**(y-1)))
            Num = sum(model.Fuel_Cell_Energy_Production[s,y,fc,t] * fuel_price /
                      (model.Fuel_Cell_Fuel_LHV[fc] * model.Fuel_Cell_Efficiency[fc]) for t in model.periods)
            if model.Fuel_Cell_Unit_Commitment == 1:                                  # start-up cost, only with unit commitment (MILP)
                start_gas = (model.Fuel_Cell_Startup_Fuel[fc]*model.Fuel_Cell_Nominal_Capacity_milp[fc]*fuel_price
                             /(model.Fuel_Cell_Fuel_LHV[fc]*model.Fuel_Cell_Efficiency[fc]))    # biogas burned heating up one module [USD per start]
                Num += sum(model.Fuel_Cell_Startup_Units[s,y,fc,t]*(start_gas + model.Fuel_Cell_Start_Cost[fc])
                           for t in model.periods)                                        # heat-up biogas + start cost (electricity consumed during start-up) per module start
            Fuel_Cost_Tot += Num / ((1 + model.Discount_Rate)**y)
        return model.Fuel_Cell_Total_Fuel_Cost_Act[s,fc] == Fuel_Cost_Tot

    # Fuel cell: same biogas and start-up cost, not discounted
    def Total_Fuel_Cell_Fuel_Cost_NonAct(model,s,fc):
        Fuel_Cost_Tot = 0
        for y in range(1, model.Years + 1):
            # Fuel_Cell_Fuel_Specific_Start_Cost and Fuel_Cell_Fuel_LHV are both per m3 of raw biogas, so the
            # volumes below are m3 biogas and the biogas price is used directly.
            fuel_price = (model.Fuel_Cell_Fuel_Specific_Start_Cost[fc]
                          * ((1 + model.Fuel_Cell_Fuel_Specific_Cost_Rate[fc])**(y-1)))
            Num = sum(model.Fuel_Cell_Energy_Production[s,y,fc,t] * fuel_price /
                      (model.Fuel_Cell_Fuel_LHV[fc] * model.Fuel_Cell_Efficiency[fc]) for t in model.periods)
            if model.Fuel_Cell_Unit_Commitment == 1:                                  # start-up cost, only with unit commitment (MILP)
                start_gas = (model.Fuel_Cell_Startup_Fuel[fc]*model.Fuel_Cell_Nominal_Capacity_milp[fc]*fuel_price
                             /(model.Fuel_Cell_Fuel_LHV[fc]*model.Fuel_Cell_Efficiency[fc]))    # biogas burned heating up one module [USD per start]
                Num += sum(model.Fuel_Cell_Startup_Units[s,y,fc,t]*(start_gas + model.Fuel_Cell_Start_Cost[fc])
                           for t in model.periods)                                        # heat-up biogas + start cost (electricity consumed during start-up) per module start
            Fuel_Cost_Tot += Num
        return model.Fuel_Cell_Total_Fuel_Cost_NonAct[s,fc] == Fuel_Cost_Tot

    def Total_Electricity_Cost_Act(model,s): 
        Electricity_Cost_Tot = 0
        for y in range(1, model.Years +1):
            if y >= model.Year_Grid_Connection:
                Num = sum(model.Energy_From_Grid[s,y,t]*model.Grid_Availability[s,y,t]*model.Grid_Purchased_El_Price/1000  for t in model.periods)
                Electricity_Cost_Tot += Num/((1+model.Discount_Rate)**y)
        return model.Total_Electricity_Cost_Act[s] == Electricity_Cost_Tot
       
    def Total_Electricity_Cost_NonAct(model,s): 
        Electricity_Cost_Tot = 0
        for y in range(1, model.Years +1):
            if y >= model.Year_Grid_Connection:
                Electricity_Cost_Tot += sum(model.Energy_From_Grid[s,y,t]*model.Grid_Availability[s,y,t]*model.Grid_Purchased_El_Price/1000  for t in model.periods)
        return model.Total_Electricity_Cost_NonAct[s] == Electricity_Cost_Tot
    
    
    def Total_Revenues_NonAct(model, s): 
        Revenues_Yearly = [0 for _ in model.years]
        for y in range(1, model.Years + 1):
            if y >= model.Year_Grid_Connection:
                Revenues_Yearly[y - 1] = sum(model.Energy_To_Grid[s, y, t] * model.Grid_Availability[s, y, t] * model.Grid_Sold_El_Price / 1000 for t in model.periods)
        return model.Total_Revenues_NonAct[s] == sum(Revenues_Yearly[y - 1] for y in model.years)

    def Total_Revenues_Act(model, s): 
        Revenues_Yearly = [0 for _ in model.years]
        for y in range(1, model.Years + 1):
            if y >= model.Year_Grid_Connection:
                Revenues_Yearly[y - 1] = sum(model.Energy_To_Grid[s, y, t] * model.Grid_Availability[s, y, t] * model.Grid_Sold_El_Price / 1000 for t in model.periods)
        return model.Total_Revenues_Act[s] == sum(Revenues_Yearly[y - 1] / ((1 + model.Discount_Rate) ** y) for y in model.years)
    
    def Battery_Replacement_Cost_Act(model,s):
        Battery_cost_in = [0 for y in model.years]
        Battery_cost_out = [0 for y in model.years]
        Battery_Yearly_cost = [0 for y in model.years]    
        for y in range(1,model.Years+1):    
            Battery_cost_in[y-1] = sum(model.Battery_Inflow[s,y,t]*model.Unitary_Battery_Replacement_Cost for t in model.periods)
            Battery_cost_out[y-1] = sum(model.Battery_Outflow[s,y,t]*model.Unitary_Battery_Replacement_Cost for t in model.periods)
            Battery_Yearly_cost[y-1] = Battery_cost_out[y-1] + Battery_cost_in[y-1]
        return model.Battery_Replacement_Cost_Act[s] == sum(Battery_Yearly_cost[y-1]/((1+model.Discount_Rate)**y) for y in model.years) 
        
    def Battery_Replacement_Cost_NonAct(model,s):
        Battery_cost_in = [0 for y in model.years]
        Battery_cost_out = [0 for y in model.years]
        Battery_Yearly_cost = [0 for y in model.years]    
        for y in range(1,model.Years+1):    
            Battery_cost_in[y-1] = sum(model.Battery_Inflow[s,y,t]*model.Unitary_Battery_Replacement_Cost for t in model.periods)
            Battery_cost_out[y-1] = sum(model.Battery_Outflow[s,y,t]*model.Unitary_Battery_Replacement_Cost for t in model.periods)
            Battery_Yearly_cost[y-1] = Battery_cost_out[y-1] + Battery_cost_in[y-1]
        return model.Battery_Replacement_Cost_NonAct[s] == sum(Battery_Yearly_cost[y-1] for y in model.years) 
    
    # Fuel cell: stack replacement: a new stack every Fuel_Cell_Stack_Lifetime years, costing a fraction of the investment cost (discounted)
    def FC_Replacement_Cost_Act(model):
        # A new stack is bought at the end of every Fuel_Cell_Stack_Lifetime years. Example: lifetime 8,
        # project 20 years: a new stack in year 8 and in year 16. The first stack is part of the investment
        # cost, and no stack is bought in the last year, as it would not be used any more.
        FC_Yearly_cost = [0 for y in model.years]                                            # Stack cost per project year [USD], 0 to start with.
        for fc in model.fuel_cell_types:
            for (y,ut) in model.years_steps:                                                 # y = project year, ut = investment step active in that year
                if y % model.Fuel_Cell_Stack_Lifetime[fc] == 0 and y < model.Years:          # y is exactly a multiple of the stack lifetime (8, 16, ...) and not the last year: a new stack in year y
                    FC_Yearly_cost[y-1] += (model.Fuel_Cell_Units[ut,fc]*model.Fuel_Cell_Nominal_Capacity_milp[fc] # Add to year y (position y-1): SOFC capacity in year y [W] * SOFC specific investment cost [USD/W] * fraction of the investment cost that is the stack [-]
                                            *model.Fuel_Cell_Specific_Investment_Cost[fc]
                                            *model.Fuel_Cell_Stack_Replacement_Fraction[fc])
        return model.FC_Replacement_Cost_Act == sum(FC_Yearly_cost[y-1]/((1+model.Discount_Rate)**y) for y in model.years) # Sum over all years, the cost of year y discounted to today by (1+r)^y [USD]

    # Fuel cell: same stack replacement cost, not discounted
    def FC_Replacement_Cost_NonAct(model):
        # Same stack costs per year as FC_Replacement_Cost_Act, but not discounted.
        FC_Yearly_cost = [0 for y in model.years]                                            # Stack cost per project year [USD], 0 to start with.
        for fc in model.fuel_cell_types:
            for (y,ut) in model.years_steps:
                if y % model.Fuel_Cell_Stack_Lifetime[fc] == 0 and y < model.Years:          # y is exactly a multiple of the stack lifetime (8, 16, ...) and not the last year: a new stack in year y
                    FC_Yearly_cost[y-1] += (model.Fuel_Cell_Units[ut,fc]*model.Fuel_Cell_Nominal_Capacity_milp[fc] # Add to year y (position y-1): SOFC capacity in year y [W] * SOFC specific investment cost [USD/W] * fraction of the investment cost that is the stack [-]
                                            *model.Fuel_Cell_Specific_Investment_Cost[fc]
                                            *model.Fuel_Cell_Stack_Replacement_Fraction[fc])
        return model.FC_Replacement_Cost_NonAct == sum(FC_Yearly_cost[y-1] for y in model.years) # Sum over all years, not discounted [USD]

     
    
    "Salvage Value"
    def Salvage_Value(model):   
        upgrade_years_list = [1 for i in range(len(model.steps))]
        s_dur = model.Step_Duration
        for i in range(1, len(model.steps)): 
            upgrade_years_list[i] = upgrade_years_list[i-1] + s_dur
        yu_tuples_list = [[] for i in model.years]
        for y in model.years:    
            for i in range(len(upgrade_years_list)-1):
                if y >= upgrade_years_list[i] and y < upgrade_years_list[i+1]:
                    yu_tuples_list[y-1] = (y, model.steps[i+1])        
                elif y >= upgrade_years_list[-1]:
                    yu_tuples_list[y-1] = (y, len(model.steps))          
        tup_list = [[] for i in range(len(model.steps)-1)]
        for i in range(0, len(model.steps) - 1):
            tup_list[i] = yu_tuples_list[s_dur*i + s_dur]
    
        if model.Steps_Number == 1:    
            SV_Ren_1 = sum(model.RES_Units_milp[1,r]*model.RES_Nominal_Capacity[r]*model.RES_Specific_Investment_Cost[r] * (model.RES_Lifetime[r]-model.Years)/model.RES_Lifetime[r] / 
                            ((1 + model.Discount_Rate)**(model.Years)) for r in model.renewable_sources)        
            SV_Ren_2 = 0 
            SV_Ren_3 = 0  
            SV_Gen_1 = sum((model.Generator_Units[1,g]*model.Generator_Nominal_Capacity_milp[g])*model.Generator_Specific_Investment_Cost[g] * (model.Generator_Lifetime[g]-model.Years)/model.Generator_Lifetime[g] / 
                            ((1 + model.Discount_Rate)**(model.Years)) for g in model.generator_types)
            SV_Gen_2 = 0
            SV_Gen_3 = 0
            # Fuel cell: salvage value of the fuel cell without its stack, same rule as the genset (SV_FC_1/2/3 per investment step)
            SV_FC_1 = sum((model.Fuel_Cell_Units[1,fc]*model.Fuel_Cell_Nominal_Capacity_milp[fc])*model.Fuel_Cell_Specific_Investment_Cost[fc]*(1-model.Fuel_Cell_Stack_Replacement_Fraction[fc]) * (model.Fuel_Cell_Lifetime[fc]-model.Years)/model.Fuel_Cell_Lifetime[fc] /   # Without the stack fraction: the stack does not last Fuel_Cell_Lifetime, see SV_FC_Stack
                            ((1 + model.Discount_Rate)**(model.Years)) for fc in model.fuel_cell_types)
            SV_FC_2 = 0
            SV_FC_3 = 0
            SV_Grid = model.Grid_Distance*model.Grid_Connection_Cost*model.Grid_Connection / ((1 + model.Discount_Rate)**(model.Years - model.Year_Grid_Connection)) 
        if model.Steps_Number == 2:    
            yt_last_up = upgrade_years_list[1]       
            SV_Ren_1 = sum(model.RES_Units_milp[1,r]*model.RES_Nominal_Capacity[r]*model.RES_Specific_Investment_Cost[r] * (model.RES_Lifetime[r]-model.Years)/model.RES_Lifetime[r] / 
                            ((1 + model.Discount_Rate)**(model.Years)) for r in model.renewable_sources)        
            SV_Ren_2 = sum((model.RES_Units_milp[2,r]-model.RES_Units_milp[1,r])*model.RES_Nominal_Capacity[r]*model.RES_Specific_Investment_Cost[r] * (model.RES_Lifetime[r]+(yt_last_up-1)-model.Years)/model.RES_Lifetime[r] / 
                            ((1 + model.Discount_Rate)**(model.Years)) for r in model.renewable_sources)        
            SV_Ren_3 = 0
            SV_Gen_1 = sum((model.Generator_Units[1,g]*model.Generator_Nominal_Capacity_milp[g])*model.Generator_Specific_Investment_Cost[g] * (model.Generator_Lifetime[g]-model.Years)/model.Generator_Lifetime[g] / 
                            ((1 + model.Discount_Rate)**(model.Years)) for g in model.generator_types)        
            SV_Gen_2 = sum((model.Generator_Units[2,g]-model.Generator_Units[1,g])*model.Generator_Specific_Investment_Cost[g] * (model.Generator_Lifetime[g]+(yt_last_up-1)-model.Years)/model.Generator_Lifetime[g] / 
                            ((1 + model.Discount_Rate)**(model.Years)) for g in model.generator_types)
            SV_Gen_3 = 0
            # Fuel cell: salvage value of the fuel cell without its stack, same rule as the genset (SV_FC_1/2/3 per investment step)
            SV_FC_1 = sum((model.Fuel_Cell_Units[1,fc]*model.Fuel_Cell_Nominal_Capacity_milp[fc])*model.Fuel_Cell_Specific_Investment_Cost[fc]*(1-model.Fuel_Cell_Stack_Replacement_Fraction[fc]) * (model.Fuel_Cell_Lifetime[fc]-model.Years)/model.Fuel_Cell_Lifetime[fc] /   # Without the stack fraction: the stack does not last Fuel_Cell_Lifetime, see SV_FC_Stack
                            ((1 + model.Discount_Rate)**(model.Years)) for fc in model.fuel_cell_types)
            SV_FC_2 = sum((model.Fuel_Cell_Units[2,fc]-model.Fuel_Cell_Units[1,fc])*model.Fuel_Cell_Nominal_Capacity_milp[fc]*model.Fuel_Cell_Specific_Investment_Cost[fc]*(1-model.Fuel_Cell_Stack_Replacement_Fraction[fc]) * (model.Fuel_Cell_Lifetime[fc]+(yt_last_up-1)-model.Years)/model.Fuel_Cell_Lifetime[fc] /   # Without the stack fraction: the stack does not last Fuel_Cell_Lifetime, see SV_FC_Stack
                            ((1 + model.Discount_Rate)**(model.Years)) for fc in model.fuel_cell_types)
            SV_FC_3 = 0
            SV_Grid = model.Grid_Distance*model.Grid_Connection_Cost*model.Grid_Connection / ((1 + model.Discount_Rate)**(model.Years - model.Year_Grid_Connection)) 
            
        if model.Steps_Number > 2:
            tup_list_2 = [[] for i in range(len(model.steps)-2)]
            for i in range(len(model.steps) - 2):
                tup_list_2[i] = yu_tuples_list[s_dur*i + s_dur]
            yt_last_up = upgrade_years_list[-1]
            ut_last_up = tup_list[-1][1]    
            ut_seclast_up = tup_list[-2][1]
    
            SV_Ren_1 = sum(model.RES_Units_milp[1,r]*model.RES_Nominal_Capacity[r]*model.RES_Specific_Investment_Cost[r] * (model.RES_Lifetime[r]-model.Years)/model.RES_Lifetime[r] / 
                            ((1 + model.Discount_Rate)**(model.Years)) for r in model.renewable_sources)    
            SV_Ren_2 = sum((model.RES_Units_milp[ut_last_up,r] - model.RES_Units_milp[ut_seclast_up,r])*model.RES_Nominal_Capacity[r]*model.RES_Specific_Investment_Cost[r] * (model.RES_Lifetime[r]+(yt_last_up-1)-model.Years)/model.RES_Lifetime[r] / 
                            ((1 + model.Discount_Rate)**(model.Years)) for r in model.renewable_sources)
            SV_Ren_3 = sum(sum((model.RES_Units_milp[ut,r] - model.RES_Units_milp[ut-1,r])*model.RES_Nominal_Capacity[r]*model.RES_Specific_Investment_Cost[r] * (model.RES_Lifetime[r]+(yt-1)-model.Years)/model.RES_Lifetime[r] / 
                            ((1+model.Discount_Rate)**model.Years) for (yt,ut) in tup_list_2) for r in model.renewable_sources)
            SV_Gen_1 = sum((model.Generator_Units[1,g]*model.Generator_Nominal_Capacity_milp[g])*model.Generator_Specific_Investment_Cost[g] * (model.Generator_Lifetime[g]-model.Years)/model.Generator_Lifetime[g] / 
                            ((1 + model.Discount_Rate)**(model.Years)) for g in model.generator_types)
            SV_Gen_2 = sum((model.Generator_Units[ut_last_up,g] - model.Generator_Units[ut_seclast_up,g])*model.Generator_Nominal_Capacity_milp[g]*model.Generator_Specific_Investment_Cost[g] * (model.Generator_Lifetime[g]+(yt_last_up-1)-model.Years)/model.Generator_Lifetime[g] / 
                            ((1 + model.Discount_Rate)**(model.Years)) for g in model.generator_types)
            SV_Gen_3 = sum(sum((model.Generator_Units[ut,g] - model.Generator_Units[ut-1,g])*model.Generator_Nominal_Capacity_milp[g]*model.Generator_Specific_Investment_Cost[g] * (model.Generator_Lifetime[g]+(yt-1)-model.Years)/model.Generator_Lifetime[g] / 
                            ((1+model.Discount_Rate)**model.Years) for (yt,ut) in tup_list_2) for g in model.generator_types)
            # Fuel cell: salvage value of the fuel cell without its stack, same rule as the genset (SV_FC_1/2/3 per investment step)
            SV_FC_1 = sum((model.Fuel_Cell_Units[1,fc]*model.Fuel_Cell_Nominal_Capacity_milp[fc])*model.Fuel_Cell_Specific_Investment_Cost[fc]*(1-model.Fuel_Cell_Stack_Replacement_Fraction[fc]) * (model.Fuel_Cell_Lifetime[fc]-model.Years)/model.Fuel_Cell_Lifetime[fc] /   # Without the stack fraction: the stack does not last Fuel_Cell_Lifetime, see SV_FC_Stack
                            ((1 + model.Discount_Rate)**(model.Years)) for fc in model.fuel_cell_types)
            SV_FC_2 = sum((model.Fuel_Cell_Units[ut_last_up,fc] - model.Fuel_Cell_Units[ut_seclast_up,fc])*model.Fuel_Cell_Nominal_Capacity_milp[fc]*model.Fuel_Cell_Specific_Investment_Cost[fc]*(1-model.Fuel_Cell_Stack_Replacement_Fraction[fc]) * (model.Fuel_Cell_Lifetime[fc]+(yt_last_up-1)-model.Years)/model.Fuel_Cell_Lifetime[fc] /   # Without the stack fraction: the stack does not last Fuel_Cell_Lifetime, see SV_FC_Stack
                            ((1 + model.Discount_Rate)**(model.Years)) for fc in model.fuel_cell_types)
            SV_FC_3 = sum(sum((model.Fuel_Cell_Units[ut,fc] - model.Fuel_Cell_Units[ut-1,fc])*model.Fuel_Cell_Nominal_Capacity_milp[fc]*model.Fuel_Cell_Specific_Investment_Cost[fc]*(1-model.Fuel_Cell_Stack_Replacement_Fraction[fc]) * (model.Fuel_Cell_Lifetime[fc]+(yt-1)-model.Years)/model.Fuel_Cell_Lifetime[fc] /   # Without the stack fraction: the stack does not last Fuel_Cell_Lifetime, see SV_FC_Stack
                            ((1+model.Discount_Rate)**model.Years) for (yt,ut) in tup_list_2) for fc in model.fuel_cell_types)
            SV_Grid = model.Grid_Distance*model.Grid_Connection_Cost*model.Grid_Connection / ((1 + model.Discount_Rate)**(model.Years - model.Year_Grid_Connection))

        # Fuel cell: salvage value of the stack in place at the end, by its unused stack life
        # The stack bought last is only partly used when the project ends; its unused part is counted as
        # salvage value, like the other components. Example: project 20 years, stack lifetime 8: the stack
        # bought in year 16 is used in years 17-20, so 4 of its 8 years are left: 4/8 of the stack cost.
        SV_FC_Stack = 0                                                                      # Salvage value of the last stack, summed over the fuel cell types; SV_FC_1/2/3 above cover the rest of the SOFC
        for fc in model.fuel_cell_types:
            Stack_Lifetime = model.Fuel_Cell_Stack_Lifetime[fc]                              # Years between stack replacements
            Last_Stack_Year = ((model.Years-1)//Stack_Lifetime)*Stack_Lifetime               # Year the last stack was bought: the last multiple of the lifetime before the final year (16 in the example), or 0 if no new stack was bought (the first stack)
            Unused_Life = (Last_Stack_Year+Stack_Lifetime-model.Years)/Stack_Lifetime        # Part of its life left at the end: it lasts until Last_Stack_Year + lifetime, the project ends at Years. Example: (16+8-20)/8 = 4/8
            SV_FC_Stack += (model.Fuel_Cell_Units[len(model.steps),fc]*model.Fuel_Cell_Nominal_Capacity_milp[fc] # SOFC capacity in the last investment step [W]
                            *model.Fuel_Cell_Specific_Investment_Cost[fc]                    #   x SOFC investment cost [USD/W]
                            *model.Fuel_Cell_Stack_Replacement_Fraction[fc]                  #   x fraction of the investment cost that is the stack [-]
                            *Unused_Life                                                     #   x unused part of its life [-]
                            /((1+model.Discount_Rate)**model.Years))                         #   discounted from the end of the project, like the other salvage values

        if model.Model_Components == 0 or model.Model_Components == 2:
            return model.Salvage_Value == SV_Ren_1 + SV_Gen_1 + SV_Ren_2 + SV_Gen_2 + SV_Ren_3 + SV_Gen_3 + SV_Grid + model.Fuel_Cell_Connection*(SV_FC_1 + SV_FC_2 + SV_FC_3 + SV_FC_Stack)
        if model.Model_Components == 1:
            return model.Salvage_Value == SV_Ren_1 + SV_Ren_2 + SV_Ren_3 + SV_Grid + model.Fuel_Cell_Connection*(SV_FC_1 + SV_FC_2 + SV_FC_3 + SV_FC_Stack)
    
    def Energy_balance(model,s,yt,ut,t): # Energy balance
        Foo = []
        for r in model.renewable_sources:
            Foo.append((s,yt,r,t))    
        Total_Renewable_Energy = sum(model.RES_Energy_Production[j] for j in Foo)    
        foo=[]
        for g in model.generator_types:
            foo.append((s,yt,g,t))    
        Total_Generator_Energy = sum(model.Generator_Energy_Total[i] for i in foo)
        # Fuel cell: its output is added as a supply in the energy balance
        foo_fc=[]
        for fc in model.fuel_cell_types:
            foo_fc.append((s,yt,fc,t))
        Total_Fuel_Cell_Energy = model.Fuel_Cell_Connection * sum(model.Fuel_Cell_Energy_Production[j] for j in foo_fc)
        if model.Grid_Connection == 1:
            En_From_Grid = model.Energy_From_Grid[s,yt,t]*model.Grid_Availability[s,yt,t]
            if model.Grid_Connection_Type == 0:
                En_To_Grid = model.Energy_To_Grid[s,yt,t]*model.Grid_Availability[s,yt,t]
            else: En_To_Grid = 0
        else:
            En_From_Grid = 0
            En_To_Grid = 0
        
        if model.Model_Components == 0:
            return model.Energy_Demand[s,yt,t] == (Total_Renewable_Energy 
                                                   + Total_Generator_Energy
                                                   + Total_Fuel_Cell_Energy
                                                   + En_From_Grid
                                                   - En_To_Grid 
                                                   + model.Battery_Outflow[s,yt,t]
                                                   - model.Battery_Inflow[s,yt,t] 
                                                   + model.Lost_Load[s,yt,t]  
                                                   - model.Energy_Curtailment[s,yt,t] )     
        if model.Model_Components == 1:
            return model.Energy_Demand[s,yt,t] == (Total_Renewable_Energy 
                                                   + Total_Fuel_Cell_Energy
                                                   + En_From_Grid
                                                   - En_To_Grid 
                                                   + model.Battery_Outflow[s,yt,t]
                                                   - model.Battery_Inflow[s,yt,t] 
                                                   + model.Lost_Load[s,yt,t]  
                                                   - model.Energy_Curtailment[s,yt,t] )     
        if model.Model_Components == 2:
            return model.Energy_Demand[s,yt,t] == (Total_Renewable_Energy 
                                                   + Total_Generator_Energy
                                                   + Total_Fuel_Cell_Energy
                                                   + En_From_Grid
                                                   - En_To_Grid 
                                                   + model.Lost_Load[s,yt,t]  
                                                   - model.Energy_Curtailment[s,yt,t] )     
        
    def Maximum_Energy_Curtailment(model,s,yt,ut,t):
        return model.Energy_Curtailment[s,yt,t] <= sum(
            model.RES_Energy_Production[s,yt,r,t] for r in model.renewable_sources
        )

    "Renewable Energy Sources constraints"
    def Renewable_Energy(model,s,yt,ut,r,t): # Energy output of the RES
        return model.RES_Energy_Production[s,yt,r,t] == model.RES_Unit_Energy_Production[s,r,t]*model.RES_Inverter_Efficiency[r]*model.RES_Units_milp[ut,r]
    
    def Renewable_Energy_Penetration(model,ut):    
        upgrade_years_list = [1 for i in range(len(model.steps))]
        s_dur = model.Step_Duration
        for i in range(1, len(model.steps)): 
            upgrade_years_list[i] = upgrade_years_list[i-1] + s_dur
        yu_tuples_list = [0 for i in model.years]
        if model.Steps_Number == 1:
            for y in model.years:        
                yu_tuples_list[y-1] = (y, 1)
        else:    
            for y in model.years:        
                for i in range(len(upgrade_years_list)-1):
                    if y >= upgrade_years_list[i] and y < upgrade_years_list[i+1]:
                        yu_tuples_list[y-1] = (y, model.steps[i+1])            
                    elif y >= upgrade_years_list[-1]:
                        yu_tuples_list[y-1] = (y, len(model.steps))       
        years_list = []
        for i in yu_tuples_list:
            if i[1]==ut:
                years_list += [i[0]]            
        Foo=[]
        for s in range(1, model.Scenarios + 1):
            for y in years_list:
                for g in range(1, model.Generator_Types+1):
                    for t in range(1,model.Periods+1):
                        Foo.append((s,y,g,t))                        
        foo=[]
        for s in range(1, model.Scenarios + 1):
            for y in years_list:
                for r in range(1, model.RES_Sources+1):
                    for t in range(1,model.Periods+1):
                        foo.append((s,y,r,t))        
        goo=[]
        for s in range(1, model.Scenarios + 1):
            for y in years_list:
                    for t in range(1,model.Periods+1):
                        goo.append((s,y,t))
        # Fuel cell: its output counts as non-renewable energy in the minimum renewable penetration, could be changed to renewable if the fuel is biogas and this variable wants to be assessed.
        ffc=[]
        for s in range(1, model.Scenarios + 1):
            for y in years_list:
                for fc in range(1, model.Fuel_Cell_Types+1):
                    for t in range(1,model.Periods+1):
                        ffc.append((s,y,fc,t))
                        
        E_gen = sum(model.Generator_Energy_Total[s,y,g,t]*model.Scenario_Weight[s]
                    for s,y,g,t in Foo)
        E_ren = sum(model.RES_Energy_Production[s,y,r,t]*model.Scenario_Weight[s]
                    for s,y,r,t in foo)
        E_fc = model.Fuel_Cell_Connection * sum(model.Fuel_Cell_Energy_Production[s,y,fc,t]*model.Scenario_Weight[s]
                    for s,y,fc,t in ffc)
        if model.Grid_Connection == 1:
            E_From_Grid = sum(model.Energy_From_Grid[s,y,t]*model.Grid_Availability[s,y,t]*model.Scenario_Weight[s]
                    for s,y,t in goo)
        else: E_From_Grid = 0
 
        return  (1 - model.Renewable_Penetration)*E_ren >= model.Renewable_Penetration*(E_gen + E_From_Grid + E_fc)    
    
    def Renewables_Min_Step_Units(model,yt,ut,r):
        if ut > 1:
            return model.RES_Units_milp[ut,r] >= model.RES_Units_milp[ut-1,r]
        elif ut == 1:
            return model.RES_Units_milp[ut,r] == model.RES_Units_milp[ut,r]
        
    "Maximum land use constraint for Renewables"
    def Renewables_Max_Land_Use(model,ut):
        return  (sum((model.RES_Units_milp[ut,r]*model.RES_Nominal_Capacity[r]*(model.RES_Specific_Area[r]/1000)) for r in model.renewable_sources)) <= model.Renewables_Total_Area
    
    "Battery Energy Storage constraints"
    def State_of_Charge(model,s,yt,ut,t): # State of Charge of the battery
        if t==1 and yt==1: # The state of charge (State_Of_Charge) for the period 0 is equal to the Battery size.
            return model.Battery_SOC[s,yt,t] == model.Battery_Units[ut]*model.Battery_Nominal_Capacity_milp*model.Battery_Initial_SOC - model.Battery_Outflow[s,yt,t]/model.Battery_Discharge_Battery_Efficiency + model.Battery_Inflow[s,yt,t]*model.Battery_Charge_Battery_Efficiency
        if t==1 and yt!=1:
            return model.Battery_SOC[s,yt,t] == model.Battery_SOC[s,yt-1,model.Periods] - model.Battery_Outflow[s,yt,t]/model.Battery_Discharge_Battery_Efficiency + model.Battery_Inflow[s,yt,t]*model.Battery_Charge_Battery_Efficiency
        else:  
            return model.Battery_SOC[s,yt,t] == model.Battery_SOC[s,yt,t-1] - model.Battery_Outflow[s,yt,t]/model.Battery_Discharge_Battery_Efficiency + model.Battery_Inflow[s,yt,t]*model.Battery_Charge_Battery_Efficiency    
    
    def Maximum_Charge(model,s,yt,ut,t): # Maximun state of charge of the Battery
        return model.Battery_SOC[s,yt,t] <= model.Battery_Units[ut]*model.Battery_Nominal_Capacity_milp
    
    def Minimum_Charge(model,s,yt,ut,t): # Minimun state of charge
        return model.Battery_SOC[s,yt,t] >= model.Battery_Units[ut]*model.Battery_Nominal_Capacity_milp*(1-model.Battery_Depth_of_Discharge)
    
    def Max_Power_Battery_Charge(model,ut): 
        return model.Battery_Maximum_Charge_Power[ut] == (model.Battery_Units[ut]*model.Battery_Nominal_Capacity_milp)/model.Maximum_Battery_Charge_Time
    
    def Max_Power_Battery_Discharge(model,ut):
        return model.Battery_Maximum_Discharge_Power[ut] == (model.Battery_Units[ut]*model.Battery_Nominal_Capacity_milp)/model.Maximum_Battery_Discharge_Time
    
    def Max_Bat_in(model,s,yt,ut,t): # Minimun flow of energy for the charge fase
        return model.Battery_Inflow[s,yt,t] <= model.Battery_Maximum_Charge_Power[ut]*model.Delta_Time
    
    def Max_Bat_out(model,s,yt,ut,t): # Minimum flow of energy for the discharge fase
        return model.Battery_Outflow[s,yt,t] <= model.Energy_Demand[s,yt,t]
        
    def Battery_Min_Capacity(model,ut):    
        return   model.Battery_Units[ut]*model.Battery_Nominal_Capacity_milp >= model.Battery_Min_Capacity[ut]
    
    def Battery_Min_Step_Capacity(model,yt,ut):    
        if ut > 1:
            return model.Battery_Units[ut] >= model.Battery_Units[ut-1]
        elif ut == 1:
            return model.Battery_Units[ut] == model.Battery_Units[ut]
    
    def Battery_Single_Flow_Discharge(model,s,yt,ut,t):
        return   model.Battery_Outflow[s,yt,t] <= model.Single_Flow_BESS[s,yt,t]*model.Battery_Maximum_Discharge_Power[ut]*model.Delta_Time
    
    def Battery_Single_Flow_Charge(model,s,yt,ut,t):
        return   model.Battery_Inflow[s,yt,t] <= (1-model.Single_Flow_BESS[s,yt,t])*model.Battery_Maximum_Charge_Power[ut]*model.Delta_Time
    
    "Diesel generator constraints"
    if Generator_Partial_Load:
     def Minimum_Generator_Energy_Partial(model,s,yt,ut,g,t): 
        return model.Generator_Energy_Partial[s,yt,g,t] >= (model.Generator_Nominal_Capacity_milp[g]*model.Generator_Min_output[g]*model.Delta_Time)*model.Generator_Partial[s,yt,g,t]
    
     def Maximum_Generator_Energy_Partial(model,s,yt,ut,g,t): 
        return model.Generator_Energy_Partial[s,yt,g,t] <= model.Generator_Nominal_Capacity_milp[g]*model.Generator_Partial[s,yt,g,t]*model.Delta_Time
    
     def Maximum_Generator_Energy_Total_1(model,s,yt,ut,g,t):
        return model.Generator_Energy_Total[s,yt,g,t] <= model.Generator_Nominal_Capacity_milp[g]*model.Generator_Units[ut,g]*model.Delta_Time
    
     def Maximum_Generator_Energy_Total_2(model,s,yt,ut,g,t):
        return model.Generator_Energy_Total[s,yt,g,t] <= model.Energy_Demand[s,yt,t]*model.Delta_Time
    
     def Generator_Energy_Total(model,s,yt,ut,g,t):
        return model.Generator_Energy_Total[s,yt,g,t] == (model.Generator_Full[s,yt,g,t]*model.Generator_Nominal_Capacity_milp[g]) + model.Generator_Energy_Partial[s,yt,g,t]
    
     def Generator_Units_Total(model,s,yt,ut,g,t):
        return model.Generator_Units[ut,g] == model.Generator_Full[s,yt,g,t] + model.Generator_Partial[s,yt,g,t]
    else:
     def Maximum_Generator_Energy_Total_1(model,s,yt,ut,g,t):
        return model.Generator_Energy_Total[s,yt,g,t] <= model.Generator_Nominal_Capacity_milp[g]*model.Generator_Units[ut,g]*model.Delta_Time
    
     def Maximum_Generator_Energy_Total_2(model,s,yt,ut,g,t): 
        return model.Generator_Energy_Total[s,yt,g,t] <= model.Energy_Demand[s,yt,t]*model.Delta_Time
    
    def Generator_Min_Step_Capacity(model,yt,ut,g):
        if ut > 1:
            return model.Generator_Units[ut,g] >= model.Generator_Units[ut-1,g]
        elif ut ==1:
            return model.Generator_Units[ut,g] == model.Generator_Units[ut,g]

    "Fuel cell constraints"
    # Fuel cell: output per hour <= installed modules x module size
    def Maximum_Fuel_Cell_Energy(model,s,yt,ut,fc,t):
        return model.Fuel_Cell_Energy_Production[s,yt,fc,t] <= model.Fuel_Cell_Units[ut,fc]*model.Fuel_Cell_Nominal_Capacity_milp[fc]*model.Delta_Time

    # Fuel cell: MILP without unit commitment: the modules cannot switch off, so the output is at least the minimum load of all installed modules
    def Minimum_Fuel_Cell_Energy(model,s,yt,ut,fc,t):
        """Without unit commitment (Fuel_Cell_Unit_Commitment = 0) the online modules are not used, so the modules
        cannot switch off: all installed modules always run between their minimum load (Fuel_Cell_Min_output)
        and 100% of their capacity."""
        return model.Fuel_Cell_Energy_Production[s,yt,fc,t] >= (
            model.Fuel_Cell_Units[ut,fc]
            * model.Fuel_Cell_Nominal_Capacity_milp[fc]
            * model.Fuel_Cell_Min_output[fc]
            * model.Delta_Time
        )

    # Fuel cell: MILP with unit commitment: modules online <= modules installed
    def Fuel_Cell_Online_Units_Limit(model,s,yt,ut,fc,t):
        """Only installed fuel-cell modules can be committed online."""
        return model.Fuel_Cell_Online_Units[s,yt,fc,t] <= model.Fuel_Cell_Units[ut,fc]

    # Fuel cell: MILP with unit commitment: output <= online modules x module size (100% load)
    def Maximum_Fuel_Cell_Online_Energy(model,s,yt,ut,fc,t):
        """Online FC modules may produce at most 100% of their rated energy."""
        return model.Fuel_Cell_Energy_Production[s,yt,fc,t] <= (
            model.Fuel_Cell_Online_Units[s,yt,fc,t]
            * model.Fuel_Cell_Nominal_Capacity_milp[fc]
            * model.Delta_Time
        )

    # Fuel cell: MILP with unit commitment: output >= online modules x minimum load, so a module is either off or between Min_output and 100%
    def Minimum_Fuel_Cell_Online_Energy(model,s,yt,ut,fc,t):
        """Online FC modules must produce at least their minimum output fraction."""
        return model.Fuel_Cell_Energy_Production[s,yt,fc,t] >= (
            model.Fuel_Cell_Online_Units[s,yt,fc,t]
            * model.Fuel_Cell_Nominal_Capacity_milp[fc]
            * model.Fuel_Cell_Min_output[fc]
            * model.Delta_Time
        )

    # Fuel cell: installed modules cannot shrink from one investment step to the next, like the genset
    def Fuel_Cell_Min_Step_Capacity(model,yt,ut,fc):
        if ut > 1:
            return model.Fuel_Cell_Units[ut,fc] >= model.Fuel_Cell_Units[ut-1,fc]
        elif ut == 1:
            return model.Fuel_Cell_Units[ut,fc] == model.Fuel_Cell_Units[ut,fc]

    # Fuel cell: MILP unit commitment: counts module starts (online now - online before), used for the start cost and heat-up biogas
    def Fuel_Cell_Startup_Definition(model, s, yt, ut, fc, t):
        """SOFC start-up detection, part of unit commitment (MILP only, Fuel_Cell_Unit_Commitment = 1).
        Without unit commitment the modules cannot switch off (Minimum_Fuel_Cell_Energy), so there are no starts.

            Fuel_Cell_Startup_Units[t] >= Fuel_Cell_Online_Units[t] - Fuel_Cell_Online_Units[t-1]

        Every counted start costs heat-up biogas (Fuel_Cell_Startup_Fuel) and a start cost
        (Fuel_Cell_Start_Cost). Both are added to the fuel-cell costs of that year in
        Total_Fuel_Cell_Fuel_Cost_Act, so they are part of the yearly variable costs that the optimisation
        minimises.
        """
        P = int(model.Periods())                                          # number of hours in one year
        if t == 1 and yt == 1:                                            # first hour of the project:
            online_prev = model.Fuel_Cell_Initial_Online[fc]              #   modules online before the start (input)
        elif t == 1:                                                      # first hour of a later year:
            online_prev = model.Fuel_Cell_Online_Units[s, yt - 1, fc, P]  #   last hour of the previous year
        else:                                                             # any other hour:
            online_prev = model.Fuel_Cell_Online_Units[s, yt, fc, t - 1]  #   previous hour of current year
        return model.Fuel_Cell_Startup_Units[s, yt, fc, t] >= (           # starts in hour t must be at least
            model.Fuel_Cell_Online_Units[s, yt, fc, t] - online_prev      #   the change in online modules
        )

    # Fuel cell: MILP unit commitment: counts module shutdowns, only for the minimum down-time (switched off in Model_Resolution)
    def Fuel_Cell_Shutdown_Definition(model, s, yt, ut, fc, t):
        """SOFC shutdown detection, part of unit commitment (MILP only).

            Fuel_Cell_Shutdown_Units[t] >= Fuel_Cell_Online_Units[t-1] - Fuel_Cell_Online_Units[t]

        A shutdown has no cost, so unlike the start-ups this variable is not part of the total yearly
        variable costs.
        """
        P = int(model.Periods())                                          # number of hours in one year
        if t == 1 and yt == 1:                                            # first hour of the project:
            online_prev = model.Fuel_Cell_Initial_Online[fc]              #   modules online before the start (input)
        elif t == 1:                                                      # first hour of a later year:
            online_prev = model.Fuel_Cell_Online_Units[s, yt - 1, fc, P]  #   last hour of the previous year
        else:                                                             # any other hour:
            online_prev = model.Fuel_Cell_Online_Units[s, yt, fc, t - 1]  #   previous hour of current year
        return model.Fuel_Cell_Shutdown_Units[s, yt, fc, t] >= (          # shutdowns in hour t must be at least
            online_prev - model.Fuel_Cell_Online_Units[s, yt, fc, t]      #   the drop in online modules
        )

    # Fuel cell: MILP unit commitment: a started module stays online Fuel_Cell_Min_Up_Time hours (switched off in Model_Resolution)
    def Fuel_Cell_Min_Up_Time(model, s, yt, ut, fc, t):
        """Minimum up-time of a started SOFC module, part of unit commitment (MILP only). It uses
        the start-ups counted by Fuel_Cell_Startup_Definition.

            Online[t] >= Startup[t] + Startup[t-1] + ... + Startup[t-(MUT-1)]

        In every hour t, the module starts of the last MUT hours (hour t included) are counted.
        The number of online modules cannot drop below this count, so a started module cannot
        shut down during its MUT hours. After that, its start leaves the count and it can
        shut down. Modules are counted, not tracked individually.

        Hour 1 of a year looks back into the last hours of the previous year. Before hour 1 of
        year 1 there are no starts to count, so the count is shorter there.
        """
        mut = int(model.Fuel_Cell_Min_Up_Time[fc])  # minimum up-time in hours, as a whole number for range()
        P = int(model.Periods())                    # number of hours in one year
        terms = []                                  # empty list, will hold the start-up variables to sum
        for k in range(mut):                        # k = hours to look back from t: 0, 1, ..., mut-1
            tau, yy = t - k, yt                     # tau = t - k is the hour looked at, yy starts as the year of t
            while tau < 1:                          # tau below 1 is no hour of this year, it lies in the previous year:
                tau += P                            #   convert it to the matching hour at the end of that year
                yy -= 1                             #   and move one year back
            if yy < 1:                              # year 0 does not exist: no earlier starts, stop looking back
                break                               #   leaves the for loop, the remaining k are skipped
            terms.append(model.Fuel_Cell_Startup_Units[s, yy, fc, tau])  # add the start-ups of (yy, tau) to the list
        return model.Fuel_Cell_Online_Units[s, yt, fc, t] >= sum(terms)  # online modules >= sum of the list. So they are not allowed to shutdown because then this value will be breached.

    # Fuel cell: MILP unit commitment: a stopped module stays offline Fuel_Cell_Min_Down_Time hours (switched off in Model_Resolution)
    def Fuel_Cell_Min_Down_Time(model, s, yt, ut, fc, t):
        """Minimum down-time of a shut-down SOFC module, part of unit commitment (MILP only). It uses
        the shutdowns counted by Fuel_Cell_Shutdown_Definition.

            Units[ut] - Online[t] >= Shutdown[t] + Shutdown[t-1] + ... + Shutdown[t-(MDT-1)]

        In every hour t, the module shutdowns of the last MDT hours (hour t included) are counted.
        The number of offline modules (installed minus online) cannot drop below this count, so a
        shut-down module cannot start again during its MDT hours. After that, its shutdown leaves
        the count and it can start. Modules are counted, not tracked individually.

        Hour 1 of a year looks back into the last hours of the previous year. Before hour 1 of
        year 1 there are no shutdowns to count, so the count is shorter there.
        """
        mdt = int(model.Fuel_Cell_Min_Down_Time[fc])  # minimum down-time in hours, as a whole number for range()
        P = int(model.Periods())                      # number of hours in one year
        terms = []                                    # empty list, will hold the shutdown variables to sum
        for k in range(mdt):                          # k = hours to look back from t: 0, 1, ..., mdt-1
            tau, yy = t - k, yt                       # tau = t - k is the hour looked at, yy starts as the year of t
            while tau < 1:                            # tau below 1 is no hour of this year, it lies in the previous year:
                tau += P                              #   convert it to the matching hour at the end of that year
                yy -= 1                               #   and move one year back
            if yy < 1:                                # year 0 does not exist: no earlier shutdowns, stop looking back
                break                                 #   leaves the for loop, the remaining k are skipped
            terms.append(model.Fuel_Cell_Shutdown_Units[s, yy, fc, tau])  # add the shutdowns of (yy, tau) to the list
        return model.Fuel_Cell_Units[ut, fc] - model.Fuel_Cell_Online_Units[s, yt, fc, t] >= sum(terms)  # offline modules >= sum of the list. So they are not allowed to startup because then this value will be breached.

    # Fuel cell: ramp-up limit: running modules rise at most Ramp_Rate per hour, a starting module may jump to its minimum load
    def Fuel_Cell_Ramp_Up(model, s, yt, ut, fc, t):
        """SOFC ramp-up limit. Should always be active: Fuel_Cell_Ramp_Constraint = 0 exists
        only for validation of the model.

            E[t] - E[t-1] <= (Ramp_Rate * running + Min_output * starting) * Nominal_Capacity * Delta_Time

        E is the SOFC energy per time step [Wh]; with hourly time steps Fuel_Cell_Ramp_Rate is a fraction of the capacity per hour.

        Modules that are online (running = Online[t] - Startup[t]), may raise its output by at most
        Ramp_Rate x its capacity per hour.

        Starting modules (starting = Startup[t]): can only jump from 0 to its minimum load (Min_output),
        the Ramp_Rate does not apply when a module is starting up and only can move within this timestep to the minimum load.
        This is done in order to separate the effects of starting up from the effects of ramping, which allows a lower ramp rate than minimum load.
        """
        P = int(model.Periods())                                                             # number of hours in one year
        # Output in the previous hour (prev):
        if t == 1 and yt == 1:                                                               # first hour of the project:
            prev = 0                                                                         #   the SOFC starts from zero
        elif t == 1:                                                                         # first hour of a later year:
            prev = model.Fuel_Cell_Energy_Production[s, yt - 1, fc, P]                       #   last hour of the previous year
        else:                                                                                # any other hour:
            prev = model.Fuel_Cell_Energy_Production[s, yt, fc, t - 1]                       #   previous hour of this year
        # Ramp limit:
        if model.Fuel_Cell_Unit_Commitment == 0:                                             # without unit commitment (check):
            return (model.Fuel_Cell_Energy_Production[s, yt, fc, t] - prev                   # rise in output from the previous hour [Wh]
                    <= model.Fuel_Cell_Ramp_Rate[fc]                                         #   <= ramp rate
                    * model.Fuel_Cell_Units[ut, fc] * model.Fuel_Cell_Nominal_Capacity_milp[fc] * model.Delta_Time) #   x installed capacity x time step [Wh]
        starting = model.Fuel_Cell_Startup_Units[s, yt, fc, t]                               # modules that start in hour t
        running = model.Fuel_Cell_Online_Units[s, yt, fc, t] - starting                      # modules that were already online and stay online
        return (model.Fuel_Cell_Energy_Production[s, yt, fc, t] - prev                       # rise in output from the previous hour [Wh]
                <= (model.Fuel_Cell_Ramp_Rate[fc] * running                                  #   <= ramp rate for each running module
                    + model.Fuel_Cell_Min_output[fc] * starting)                             #   + minimum load for each starting module
                * model.Fuel_Cell_Nominal_Capacity_milp[fc] * model.Delta_Time)              #   x module capacity x time step [Wh]

    # Fuel cell: ramp-down limit: running modules fall at most Ramp_Rate per hour, a stopping module leaves from its minimum load
    def Fuel_Cell_Ramp_Down(model, s, yt, ut, fc, t):
        """SOFC ramp-down limit. Should always be active: Fuel_Cell_Ramp_Constraint = 0 exists
        only for validation of the model.

            E[t-1] - E[t] <= (Ramp_Rate * running + Min_output * stopping) * Nominal_Capacity * Delta_Time

        E is the SOFC energy per time step [Wh]; with hourly time steps Fuel_Cell_Ramp_Rate is a fraction of the capacity per hour.

        Modules that stay online (running = Online[t] - Startup[t]) may lower their output by at most
        Ramp_Rate x their capacity per hour.

        Stopping modules (stopping = Online[t-1] - Online[t] + Startup[t], so no shutdown variable is needed):
        can only drop from their minimum load (Min_output) to 0, the Ramp_Rate does not apply when a module is
        shutting down. A module above its minimum load therefore has to ramp down first.
        This is done in order to separate the effects of shutting down from the effects of ramping, which allows a lower ramp rate than minimum load.
        """
        P = int(model.Periods())                                                             # number of hours in one year
        # Output in the previous hour (prev):
        if t == 1 and yt == 1:                                                               # first hour of the project:
            return Constraint.Skip                                                           #   no previous hour, so no constraint
        elif t == 1:                                                                         # first hour of a later year:
            prev = model.Fuel_Cell_Energy_Production[s, yt - 1, fc, P]                       #   last hour of the previous year
        else:                                                                                # any other hour:
            prev = model.Fuel_Cell_Energy_Production[s, yt, fc, t - 1]                       #   previous hour of this year
        # Ramp limit:
        if model.Fuel_Cell_Unit_Commitment == 0:                                             # without unit commitment (check):
            return (prev - model.Fuel_Cell_Energy_Production[s, yt, fc, t]                   # fall in output from the previous hour [Wh]
                    <= model.Fuel_Cell_Ramp_Rate[fc]                                         #   <= ramp rate
                    * model.Fuel_Cell_Units[ut, fc] * model.Fuel_Cell_Nominal_Capacity_milp[fc] * model.Delta_Time) #   x installed capacity x time step [Wh]
        starting = model.Fuel_Cell_Startup_Units[s, yt, fc, t]                               # modules that start in hour t
        running = model.Fuel_Cell_Online_Units[s, yt, fc, t] - starting                      # modules that stay online
        online_prev = (model.Fuel_Cell_Online_Units[s, yt - 1, fc, P] if t == 1              # online modules in the previous hour: last hour of the previous year
                       else model.Fuel_Cell_Online_Units[s, yt, fc, t - 1])                  #   or previous hour of this year
        stopping = online_prev - model.Fuel_Cell_Online_Units[s, yt, fc, t] + starting       # modules that shut down in hour t
        return (prev - model.Fuel_Cell_Energy_Production[s, yt, fc, t]                       # fall in output from the previous hour [Wh]
                <= (model.Fuel_Cell_Ramp_Rate[fc] * running                                  #   <= ramp rate for each running module
                    + model.Fuel_Cell_Min_output[fc] * stopping)                             #   + minimum load for each stopping module
                * model.Fuel_Cell_Nominal_Capacity_milp[fc] * model.Delta_Time)              #   x module capacity x time step [Wh]

    # Islanding back-up (new): during a grid outage a grid-forming source (genset, battery; off-grid also the fuel cell) covers a share of demand
    def Islanding_Generator_Backup(model, s, yt, ut, t):
        """Islanding back-up: during a grid outage, grid-forming components must supply at least a
        minimum share of the demand (only built when Islanding_Backup_Constraint == 1).

            grid_forming_supply[t] >= Islanding_Backup_Share * Demand[t]

        Hours in which there is no outage (Grid_Availability = 1) are skipped. Which components
        count as grid_forming_supply depends on Model_Components: genset output and battery discharge (0),
        battery discharge only (1) or genset output only (2).

        PV and wind are grid-following and never count: they can only supply the rest of the demand,
        next to a grid-forming source. The SOFC depends on the grid connection:
        - With a grid connection (Grid_Connection = 1) it is assumed to have a grid-following inverter that follows the grid-forming components, which have to fulfil the islanding backup share.
        - Off-grid (Grid_Connection = 0) Grid_Availability is 0 in every hour, so the islanding backup share applies in
          every hour. There the SOFC is assumed to have a grid-forming inverter and counts as grid-forming supply.
        """
        if model.Grid_Availability[s, yt, t] != 0:                                         # grid available in this hour: no islanding,
            return Constraint.Skip                                                         # no constraint applied for this hour
        Min_Islanding_Energy = model.Islanding_Backup_Share * model.Energy_Demand[s, yt, t] # energy the grid-forming sources must supply at least in this hour [Wh]
        grid_forming_sofc_supply = 0                                                       # SOFC counts only off-grid (with a grid connection it follows the grid)
        if model.Grid_Connection == 0 and model.Fuel_Cell_Connection == 1:                 # off-grid with an SOFC; without an SOFC its output variable is free, so it must not count
            grid_forming_sofc_supply = sum(model.Fuel_Cell_Energy_Production[s, yt, fc, t] for fc in model.fuel_cell_types) #   total SOFC output in this hour [Wh]
        if model.Model_Components == 1:                                                    # batteries only (no genset):
            return model.Battery_Outflow[s, yt, t] + grid_forming_sofc_supply >= Min_Islanding_Energy #   battery discharge + SOFC must cover the share
        grid_forming_gen_supply = sum(model.Generator_Energy_Total[s, yt, g, t] for g in model.generator_types) # total genset output in this hour [Wh]
        if model.Model_Components == 0:                                                    # batteries and gensets:
            return grid_forming_gen_supply + model.Battery_Outflow[s, yt, t] + grid_forming_sofc_supply >= Min_Islanding_Energy #   genset + battery discharge + SOFC must cover the share
        return grid_forming_gen_supply + grid_forming_sofc_supply >= Min_Islanding_Energy  # gensets only (Model_Components = 2): genset + SOFC must cover the share

    "Lost load constraints"
    def Maximum_Lost_Load(model,s,yt): # Maximum admittable lost load
        return model.Lost_Load_Fraction >= (sum(model.Lost_Load[s,yt,t] for t in model.periods)/sum(model.Energy_Demand[s,yt,t] for t in model.periods))
    
    "Emission constraints"
    def RES_emission(model): #LCA emissions of RES
        upgrade_years_list = [1 for i in range(len(model.steps))]
        s_dur = model.Step_Duration 
        for i in range(1, len(model.steps)): 
            upgrade_years_list[i] = upgrade_years_list[i-1] + s_dur  
        yu_tuples_list = [[] for i in model.years]  
        for y in model.years:      
            for i in range(len(upgrade_years_list)-1):
                if y >= upgrade_years_list[i] and y < upgrade_years_list[i+1]:
                    yu_tuples_list[y-1] = (y, model.steps[i+1])          
                elif y >= upgrade_years_list[-1]:
                    yu_tuples_list[y-1] = (y, len(model.steps))            
        tup_list = [[] for i in range(len(model.steps)-1)]  
        for i in range(0, len(model.steps) - 1):
            tup_list[i] = yu_tuples_list[model.Step_Duration*i + model.Step_Duration]  
            
        return model.RES_emission == sum(model.RES_unit_CO2_emission[r]*model.RES_Units_milp[1,r]*model.RES_Nominal_Capacity[r]/1e3 for r in model.renewable_sources)+sum(sum(model.RES_unit_CO2_emission[r]*(model.RES_Units_milp[ut,r]-model.RES_Units_milp[ut-1,r])*model.RES_Nominal_Capacity[r]/1e3 for (yt,ut) in tup_list) for r in model.renewable_sources)

    def GEN_emission(model): #LCA emissions of generator
        upgrade_years_list = [1 for i in range(len(model.steps))]
        s_dur = model.Step_Duration 
        for i in range(1, len(model.steps)): 
            upgrade_years_list[i] = upgrade_years_list[i-1] + s_dur  
        yu_tuples_list = [[] for i in model.years]  
        for y in model.years:      
            for i in range(len(upgrade_years_list)-1):
                if y >= upgrade_years_list[i] and y < upgrade_years_list[i+1]:
                    yu_tuples_list[y-1] = (y, model.steps[i+1])          
                elif y >= upgrade_years_list[-1]:
                    yu_tuples_list[y-1] = (y, len(model.steps))            
        tup_list = [[] for i in range(len(model.steps)-1)]  
        for i in range(0, len(model.steps) - 1):
            tup_list[i] = yu_tuples_list[model.Step_Duration*i + model.Step_Duration]
            
        return model.GEN_emission == sum((model.Generator_Units[1,g]*model.Generator_Nominal_Capacity_milp[g])/1e3*model.GEN_unit_CO2_emission[g] for g in model.generator_types)+sum(sum(((model.Generator_Units[ut,g]-model.Generator_Units[ut-1,g])*model.Generator_Nominal_Capacity_milp[g])/1e3*model.GEN_unit_CO2_emission[g] for (yt,ut) in tup_list) for g in model.generator_types)
    
    def FUEL_emission(model,s,yt,ut,g,t): #Emissions from fuel consumption
        return model.FUEL_emission[s,yt,g,t] == model.Generator_Energy_Total[s,yt,g,t]/model.Fuel_LHV[g]/model.Generator_Efficiency[g]*model.FUEL_unit_CO2_emission[g] 
    
    def GRID_emission(model, s, y, t):
        if y >= model.Year_Grid_Connection:
            return model.GRID_emission[s,y,t] == model.Energy_From_Grid[s,y,t] * model.National_Grid_Specific_CO2_emissions/1e3
        else:
            return model.GRID_emission[s, y, t] == 0
     
    def BESS_emission(model): #LCA emissions of battery
        upgrade_years_list = [1 for i in range(len(model.steps))]
        s_dur = model.Step_Duration 
        for i in range(1, len(model.steps)): 
            upgrade_years_list[i] = upgrade_years_list[i-1] + s_dur  
        yu_tuples_list = [[] for i in model.years]  
        for y in model.years:      
            for i in range(len(upgrade_years_list)-1):
                if y >= upgrade_years_list[i] and y < upgrade_years_list[i+1]:
                    yu_tuples_list[y-1] = (y, model.steps[i+1])          
                elif y >= upgrade_years_list[-1]:
                    yu_tuples_list[y-1] = (y, len(model.steps))            
        tup_list = [[] for i in range(len(model.steps)-1)]  
        for i in range(0, len(model.steps) - 1):
            tup_list[i] = yu_tuples_list[model.Step_Duration*i + model.Step_Duration]
            
        return model.BESS_emission == (model.Battery_Units[1]*model.Battery_Nominal_Capacity_milp)/1e3*model.BESS_unit_CO2_emission+sum(((model.Battery_Units[ut]-model.Battery_Units[ut-1])*model.Battery_Nominal_Capacity_milp)/1e3*model.BESS_unit_CO2_emission for (yt,ut) in tup_list)
        
    def Scenario_FUEL_emission(model,s): 
        return model.Scenario_FUEL_emission[s] == sum(sum(sum(model.Generator_Energy_Total[s,y,g,t]/model.Fuel_LHV[g]/model.Generator_Efficiency[g]*model.FUEL_unit_CO2_emission[g]  for t in model.periods) for y in model.years) for g in model.generator_types) 
    
    def Scenario_GRID_emission(model, s):
        Total_Grid_Emission = 0
        for y in range(1, model.Years + 1):
            if y >= model.Year_Grid_Connection:
                Total_Grid_Emission += sum(model.Energy_From_Grid[s, y, t] * model.National_Grid_Specific_CO2_emissions / 1e3 for t in model.periods)
        return model.Scenario_GRID_emission[s] == Total_Grid_Emission
    
    "Grid constraints"  
    def Maximum_Power_From_Grid(model,s,y,t):
        if y < model.Year_Grid_Connection or model.Grid_Availability[s, y, t] == 0:
            return model.Energy_From_Grid[s,y,t] == 0
        else:
            return model.Energy_From_Grid[s,y,t] <= model.Maximum_Grid_Power*1000*model.Delta_Time
    
    def Maximum_Power_To_Grid(model,s,y,t):
        if y < model.Year_Grid_Connection or model.Grid_Connection_Type == 1 or model.Grid_Availability[s, y, t] == 0:
            return model.Energy_To_Grid[s, y, t] == 0
        elif model.Grid_Connection_Type == 0:
            return model.Energy_To_Grid[s, y, t] <= model.Maximum_Grid_Power*1000*model.Delta_Time
        
    def Single_Flow_Energy_To_Grid(model,s,yt,ut,t):
        return model.Energy_To_Grid[s,yt,t] <= model.Single_Flow_Grid[s,yt,t]*model.Large_Constant
        
    def Single_Flow_Energy_From_Grid(model,s,yt,ut,t):
        return model.Energy_From_Grid[s,yt,t] <= (1-model.Single_Flow_Grid[s,yt,t])*model.Large_Constant
   
     
#%% 

# --- Brownfield ---
    
class Constraints_Brownfield_Milp():
    current_directory = os.path.dirname(os.path.abspath(__file__))
    inputs_directory = os.path.join(current_directory, '..', 'Inputs')
    data_file_path = os.path.join(inputs_directory, 'Parameters.dat')
    Data_import = open(data_file_path).readlines()
    for i in range(len(Data_import)):
     if "param: Generator_Partial_Load" in Data_import[i]:      
        Generator_Partial_Load = int((re.findall('\d+',Data_import[i])[0]))
     if "param: Fuel_Specific_Cost_Calculation" in Data_import[i]:      
            Fuel_Specific_Cost_Calculation = int((re.findall('\d+',Data_import[i])[0]))

    "Objective function"
    def Net_Present_Cost_Obj(model): 
        return (sum(model.Scenario_Net_Present_Cost[s]*model.Scenario_Weight[s] for s in model.scenarios))
    
    def CO2_emission_Obj(model):
        return (sum(model.Scenario_CO2_emission[s]*model.Scenario_Weight[s] for s in model.scenarios))
    
    def Total_Variable_Cost_Obj(model):
        return (sum(model.Total_Scenario_Variable_Cost_NonAct[s]*model.Scenario_Weight[s] for s in model.scenarios))
    
    "Net Present Cost"
    def Net_Present_Cost(model):   
        return model.Net_Present_Cost == (sum(model.Scenario_Net_Present_Cost[s]*model.Scenario_Weight[s] for s in model.scenarios))
    
    # def Scenario_Net_Present_Cost(model,s): 
    #     foo = []
    #     for g in range(1,model.Generator_Types+1):
    #             foo.append((s,g))            
    #     Fuel_Cost = sum(model.Total_Fuel_Cost_Act[s,g] for s,g in foo)    
    #     return model.Scenario_Net_Present_Cost[s] == (model.Investment_Cost + model.Operation_Maintenance_Cost_Act + model.Battery_Replacement_Cost_Act[s] 
    #             + model.Scenario_Lost_Load_Cost_Act[s] + Fuel_Cost - model.Salvage_Value)   
    
    def Scenario_Net_Present_Cost(model,s): 
        return model.Scenario_Net_Present_Cost[s] == (model.Investment_Cost + model.Total_Scenario_Variable_Cost_Act[s] - model.Salvage_Value)   
    
    def Total_Variable_Cost(model):
        return model.Total_Variable_Cost == (sum(model.Total_Scenario_Variable_Cost_NonAct[s]*model.Scenario_Weight[s] for s in model.scenarios))
    
    def CO2_emission(model):
        return model.CO2_emission == (sum(model.Scenario_CO2_emission[s]*model.Scenario_Weight[s] for s in model.scenarios))
    
    def Scenario_CO2_emission(model,s):
        if model.Grid_Connection == 1:
            if model.Model_Components == 0:
                return model.Scenario_CO2_emission[s] ==  (model.RES_emission + model.GEN_emission + model.BESS_emission + model.Scenario_FUEL_emission[s] + model.Scenario_GRID_emission[s])
            if model.Model_Components == 1:
                return model.Scenario_CO2_emission[s] ==  (model.RES_emission + model.BESS_emission + model.Scenario_GRID_emission[s])
            if model.Model_Components == 2:
                return model.Scenario_CO2_emission[s] ==  (model.RES_emission + model.GEN_emission + model.Scenario_FUEL_emission[s] + model.Scenario_GRID_emission[s])
        else:
            if model.Model_Components == 0:
                return model.Scenario_CO2_emission[s] ==  (model.RES_emission + model.GEN_emission + model.BESS_emission + model.Scenario_FUEL_emission[s])
            if model.Model_Components == 1:
                return model.Scenario_CO2_emission[s] ==  (model.RES_emission + model.BESS_emission)
            if model.Model_Components == 2:
                return model.Scenario_CO2_emission[s] ==  (model.RES_emission + model.GEN_emission + model.Scenario_FUEL_emission[s])
    
    "Investment cost"
    def Investment_Cost(model):  
        upgrade_years_list = [1 for i in range(len(model.steps))]
        s_dur = model.Step_Duration 
        for i in range(1, len(model.steps)): 
            upgrade_years_list[i] = upgrade_years_list[i-1] + s_dur  
        yu_tuples_list = [[] for i in model.years]  
        for y in model.years:      
            for i in range(len(upgrade_years_list)-1):
                if y >= upgrade_years_list[i] and y < upgrade_years_list[i+1]:
                    yu_tuples_list[y-1] = (y, model.steps[i+1])          
                elif y >= upgrade_years_list[-1]:
                    yu_tuples_list[y-1] = (y, len(model.steps))            
        tup_list = [[] for i in range(len(model.steps)-1)]  
        for i in range(0, len(model.steps) - 1):
            tup_list[i] = yu_tuples_list[model.Step_Duration*i + model.Step_Duration] 
          
        Inv_Ren = sum(((model.RES_Units_milp[1,r]*model.RES_Nominal_Capacity[r]-model.RES_capacity[r])*model.RES_Specific_Investment_Cost[r])
                        + sum((((model.RES_Units_milp[ut,r] - model.RES_Units_milp[ut-1,r])*model.RES_Nominal_Capacity[r]*model.RES_Specific_Investment_Cost[r]))/((1+model.Discount_Rate)**(yt-1))
                        for (yt,ut) in tup_list) for r in model.renewable_sources)  
        Inv_Gen = sum((((model.Generator_Units[1,g]*model.Generator_Nominal_Capacity_milp[g])-model.Generator_capacity[g])*model.Generator_Specific_Investment_Cost[g])
                        + sum((((model.Generator_Units[ut,g] - model.Generator_Units[ut-1,g])*model.Generator_Nominal_Capacity_milp[g]*model.Generator_Specific_Investment_Cost[g]))/((1+model.Discount_Rate)**(yt-1))
                        for (yt,ut) in tup_list) for g in model.generator_types)
        Inv_Bat = ((((model.Battery_Units[1]*model.Battery_Nominal_Capacity_milp)-model.Battery_capacity)*model.Battery_Specific_Investment_Cost)
                        + sum((((model.Battery_Units[ut] - model.Battery_Units[ut-1])*model.Battery_Nominal_Capacity_milp*model.Battery_Specific_Investment_Cost))/((1+model.Discount_Rate)**(yt-1))
                        for (yt,ut) in tup_list))
        # Fuel cell: investment cost like the other components: modules x module size, step 1 plus the discounted upgrades; existing capacity is not paid again. x Fuel_Cell_Connection, so 0 without a fuel cell
        Inv_FC = model.Fuel_Cell_Connection * sum((((model.Fuel_Cell_Units[1,fc]*model.Fuel_Cell_Nominal_Capacity_milp[fc])-model.Fuel_Cell_capacity[fc])*model.Fuel_Cell_Specific_Investment_Cost[fc])
                        + sum((((model.Fuel_Cell_Units[ut,fc] - model.Fuel_Cell_Units[ut-1,fc])*model.Fuel_Cell_Nominal_Capacity_milp[fc]*model.Fuel_Cell_Specific_Investment_Cost[fc]))/((1+model.Discount_Rate)**(yt-1))
                        for (yt,ut) in tup_list) for fc in model.fuel_cell_types)
        Inv_Grid = 0
        for y in model.years:
            if y >= model.Year_Grid_Connection:
                Inv_Grid += (model.Grid_Connection_Cost * model.Grid_Distance)/((1+model.Discount_Rate)**(y-1)) 
        
        if model.Model_Components == 0:
            investment_cost = Inv_Ren + Inv_Gen + Inv_Bat + Inv_FC
            if model.Grid_Connection: investment_cost += Inv_Grid
            return model.Investment_Cost == investment_cost 
        if model.Model_Components == 1:
            investment_cost = Inv_Ren + Inv_Bat + Inv_FC
            if model.Grid_Connection: investment_cost += Inv_Grid
            return model.Investment_Cost == investment_cost      
        if model.Model_Components == 2:
            investment_cost = Inv_Ren + Inv_Gen + Inv_FC
            if model.Grid_Connection: investment_cost += Inv_Grid
            return model.Investment_Cost == investment_cost  
    
    def Investment_Cost_Limit(model):
        return model.Investment_Cost <= model.Investment_Cost_Limit
       
    "Fixed O&M costs"
    def Operation_Maintenance_Cost_Act(model):
        OyM_Ren = sum(sum((model.RES_Units_milp[ut,r]*model.RES_Nominal_Capacity[r]*model.RES_Specific_Investment_Cost[r]*model.RES_Specific_OM_Cost[r])/((
                        1+model.Discount_Rate)**yt)for (yt,ut) in model.years_steps)for r in model.renewable_sources)
        OyM_Gen = sum(sum(((model.Generator_Units[ut,g]*model.Generator_Nominal_Capacity_milp[g])*model.Generator_Specific_Investment_Cost[g]*model.Generator_Specific_OM_Cost[g])/((
                        1+model.Discount_Rate)**yt)for (yt,ut) in model.years_steps)for g in model.generator_types)
        OyM_Bat = sum((model.Battery_Units[ut]*model.Battery_Nominal_Capacity_milp*model.Battery_Specific_Investment_Cost*model.Battery_Specific_OM_Cost)/((
                        1+model.Discount_Rate)**yt)for (yt,ut) in model.years_steps)
        # Fuel cell: yearly O&M = installed capacity x investment cost x O&M fraction, like the genset
        OyM_FC = model.Fuel_Cell_Connection * sum(sum((model.Fuel_Cell_Units[ut,fc]*model.Fuel_Cell_Nominal_Capacity_milp[fc]*model.Fuel_Cell_Specific_Investment_Cost[fc]*model.Fuel_Cell_Specific_OM_Cost[fc])/((
                        1+model.Discount_Rate)**yt) for (yt,ut) in model.years_steps) for fc in model.fuel_cell_types)
        OyM_Grid = 0
        for y in model.years:
            if y >= model.Year_Grid_Connection:
                OyM_Grid += (model.Grid_Connection_Cost * model.Grid_Distance * model.Grid_Maintenance_Cost)/((1+model.Discount_Rate)**(y)) 
        
        if model.Model_Components == 0:
            cost = OyM_Ren + OyM_Gen + OyM_Bat + OyM_FC
            if model.Grid_Connection: cost += OyM_Grid
            return model.Operation_Maintenance_Cost_Act == cost
        if model.Model_Components == 1:
            cost = OyM_Ren + OyM_Bat + OyM_FC
            if model.Grid_Connection: cost += OyM_Grid
            return model.Operation_Maintenance_Cost_Act == cost
        if model.Model_Components == 2:
            cost = OyM_Ren + OyM_Gen + OyM_FC
            if model.Grid_Connection: cost += OyM_Grid
            return model.Operation_Maintenance_Cost_Act == cost 

    
    def Operation_Maintenance_Cost_NonAct(model):
        OyM_Ren = sum(sum((model.RES_Units_milp[ut,r]*model.RES_Nominal_Capacity[r]*model.RES_Specific_Investment_Cost[r]*model.RES_Specific_OM_Cost[r])
                        for (yt,ut) in model.years_steps)for r in model.renewable_sources)
        OyM_Gen = sum(sum(((model.Generator_Units[ut,g]*model.Generator_Nominal_Capacity_milp[g])*model.Generator_Specific_Investment_Cost[g]*model.Generator_Specific_OM_Cost[g])
                        for (yt,ut) in model.years_steps)for g in model.generator_types)
        OyM_Bat = sum((model.Battery_Units[ut]*model.Battery_Nominal_Capacity_milp*model.Battery_Specific_Investment_Cost*model.Battery_Specific_OM_Cost)
                        for (yt,ut) in model.years_steps)
        # Fuel cell: yearly O&M = installed capacity x investment cost x O&M fraction, like the genset
        OyM_FC = model.Fuel_Cell_Connection * sum(sum(model.Fuel_Cell_Units[ut,fc]*model.Fuel_Cell_Nominal_Capacity_milp[fc]*model.Fuel_Cell_Specific_Investment_Cost[fc]*model.Fuel_Cell_Specific_OM_Cost[fc]
                        for (yt,ut) in model.years_steps) for fc in model.fuel_cell_types)
        OyM_Grid = 0
        for y in model.years:
            if y >= model.Year_Grid_Connection:
                OyM_Grid += (model.Grid_Connection_Cost * model.Grid_Distance * model.Grid_Maintenance_Cost)
        
        
        if model.Model_Components == 0:
            cost = OyM_Ren + OyM_Gen + OyM_Bat + OyM_FC
            if model.Grid_Connection: cost += OyM_Grid
            return model.Operation_Maintenance_Cost_NonAct == cost 
        if model.Model_Components == 1:
            cost = OyM_Ren + OyM_Bat + OyM_FC
            if model.Grid_Connection: cost += OyM_Grid
            return model.Operation_Maintenance_Cost_NonAct == cost 
        if model.Model_Components == 2:
            cost = OyM_Ren + OyM_Gen + OyM_FC
            if model.Grid_Connection: cost += OyM_Grid
            return model.Operation_Maintenance_Cost_NonAct == cost  

    
    "Variable costs"
    def Total_Variable_Cost_Act(model):
        return model.Total_Variable_Cost_Act == (sum(model.Total_Scenario_Variable_Cost_Act[s]*model.Scenario_Weight[s] for s in model.scenarios))
    
    def Scenario_Variable_Cost_Act(model, s):
        foo = []
        for g in range(1,model.Generator_Types+1):
                foo.append((s,g))   
        Fuel_Cost = sum(model.Total_Fuel_Cost_Act[s,g] for s,g in foo)   
        # Fuel cell: biogas and start-up cost; added below to the variable cost together with the stack replacement cost (FC_Replacement_Cost)
        Fuel_Cell_Fuel_Cost = model.Fuel_Cell_Connection * sum(model.Fuel_Cell_Total_Fuel_Cost_Act[s,fc] for fc in model.fuel_cell_types)
        if model.Grid_Connection == 1:
            Electricity_Cost = model.Total_Electricity_Cost_Act[s] 
            if model.Grid_Connection_Type == 0:
                Electricity_Revenues = model.Total_Revenues_Act[s]
            else: Electricity_Revenues = 0
        else:
            Electricity_Cost = 0
            Electricity_Revenues = 0
        
        if model.Model_Components == 0:
            return model.Total_Scenario_Variable_Cost_Act[s] == model.Operation_Maintenance_Cost_Act + model.Battery_Replacement_Cost_Act[s] + model.Fuel_Cell_Connection*model.FC_Replacement_Cost_Act + model.Scenario_Lost_Load_Cost_Act[s] + Fuel_Cost + Fuel_Cell_Fuel_Cost + Electricity_Cost - Electricity_Revenues
        if model.Model_Components == 1:
            return model.Total_Scenario_Variable_Cost_Act[s] == model.Operation_Maintenance_Cost_Act + model.Battery_Replacement_Cost_Act[s] + model.Fuel_Cell_Connection*model.FC_Replacement_Cost_Act + model.Scenario_Lost_Load_Cost_Act[s] + Fuel_Cell_Fuel_Cost + Electricity_Cost - Electricity_Revenues
        if model.Model_Components == 2:
            return model.Total_Scenario_Variable_Cost_Act[s] == model.Operation_Maintenance_Cost_Act + model.Fuel_Cell_Connection*model.FC_Replacement_Cost_Act + model.Scenario_Lost_Load_Cost_Act[s] + Fuel_Cost + Fuel_Cell_Fuel_Cost + Electricity_Cost - Electricity_Revenues
    
    def Scenario_Variable_Cost_NonAct(model, s): 
        foo = []
        for g in range(1,model.Generator_Types+1):
            foo.append((s,g))   
        Fuel_Cost = sum(model.Total_Fuel_Cost_NonAct[s,g] for s,g in foo)  
        # Fuel cell: biogas and start-up cost; added below to the variable cost together with the stack replacement cost (FC_Replacement_Cost)
        Fuel_Cell_Fuel_Cost = model.Fuel_Cell_Connection * sum(model.Fuel_Cell_Total_Fuel_Cost_NonAct[s,fc] for fc in model.fuel_cell_types)
        if model.Grid_Connection == 1:
            Electricity_Cost = model.Total_Electricity_Cost_NonAct[s] 
            if model.Grid_Connection_Type == 0:
                Electricity_Revenues = model.Total_Revenues_NonAct[s]
            else: Electricity_Revenues = 0
        else:
            Electricity_Cost = 0
            Electricity_Revenues = 0
        
        if model.Model_Components == 0:
            return model.Total_Scenario_Variable_Cost_NonAct[s] == model.Operation_Maintenance_Cost_NonAct + model.Battery_Replacement_Cost_NonAct[s] + model.Fuel_Cell_Connection*model.FC_Replacement_Cost_NonAct + model.Scenario_Lost_Load_Cost_NonAct[s] + Fuel_Cost + Fuel_Cell_Fuel_Cost + Electricity_Cost - Electricity_Revenues
        if model.Model_Components == 1:
            return model.Total_Scenario_Variable_Cost_NonAct[s] == model.Operation_Maintenance_Cost_NonAct + model.Battery_Replacement_Cost_NonAct[s] + model.Fuel_Cell_Connection*model.FC_Replacement_Cost_NonAct + model.Scenario_Lost_Load_Cost_NonAct[s] + Fuel_Cell_Fuel_Cost + Electricity_Cost - Electricity_Revenues
        if model.Model_Components == 2:
            return model.Total_Scenario_Variable_Cost_NonAct[s] == model.Operation_Maintenance_Cost_NonAct + model.Fuel_Cell_Connection*model.FC_Replacement_Cost_NonAct + model.Scenario_Lost_Load_Cost_NonAct[s] + Fuel_Cost + Fuel_Cell_Fuel_Cost + Electricity_Cost - Electricity_Revenues
    
    def Scenario_Lost_Load_Cost_Act(model,s):    
        Cost_Lost_Load = 0         
        for y in range(1, model.Years +1):
            Num = sum(model.Lost_Load[s,y,t]*model.Lost_Load_Specific_Cost for t in model.periods)
            Cost_Lost_Load += Num/((1+model.Discount_Rate)**y)
        return  model.Scenario_Lost_Load_Cost_Act[s] == Cost_Lost_Load
    
    def Scenario_Lost_Load_Cost_NonAct(model,s):
        Cost_Lost_Load = 0         
        for y in range(1, model.Years +1):
            Num = sum(model.Lost_Load[s,y,t]*model.Lost_Load_Specific_Cost for t in model.periods)
            Cost_Lost_Load += Num
        return  model.Scenario_Lost_Load_Cost_NonAct[s] == Cost_Lost_Load

    if Generator_Partial_Load == 1 and Fuel_Specific_Cost_Calculation == 0:
     "Partial Load Effect"
     def Total_Fuel_Cost_Act(model,s,g):
        Fuel_Cost_Tot = 0
        for y in range(1, model.Years +1):
            Num = sum(((model.Generator_Full[s,y,g,t]*model.Generator_Nominal_Capacity_milp[g]*model.Generator_Marginal_Cost_1[g])+(model.Generator_Marginal_Cost_milp_1[g]*model.Generator_Energy_Partial[s,y,g,t])+(model.Generator_Partial[s,y,g,t]*model.Generator_Start_Cost_1[g])) for t in model.periods)
            Fuel_Cost_Tot += Num/((1+model.Discount_Rate)**y)
        return model.Total_Fuel_Cost_Act[s,g] == Fuel_Cost_Tot
       
     def Total_Fuel_Cost_NonAct(model,s,g):
        Fuel_Cost_Tot = 0
        for y in range(1, model.Years +1):
            Num = sum(((model.Generator_Full[s,y,g,t]*model.Generator_Nominal_Capacity_milp[g]*model.Generator_Marginal_Cost_1[g])+(model.Generator_Marginal_Cost_milp_1[g]*model.Generator_Energy_Partial[s,y,g,t])+(model.Generator_Partial[s,y,g,t]*model.Generator_Start_Cost_1[g])) for t in model.periods)
            Fuel_Cost_Tot += Num
        return model.Total_Fuel_Cost_NonAct[s,g] == Fuel_Cost_Tot
    elif Generator_Partial_Load == 1 and Fuel_Specific_Cost_Calculation == 1:
     def Total_Fuel_Cost_Act(model,s,g):
        Fuel_Cost_Tot = 0
        for y in range(1, model.Years +1):
            Num = sum(((model.Generator_Full[s,y,g,t]*model.Generator_Nominal_Capacity_milp[g]*model.Generator_Marginal_Cost[g,y])+(model.Generator_Marginal_Cost_milp[g,y]*model.Generator_Energy_Partial[s,y,g,t])+(model.Generator_Partial[s,y,g,t]*model.Generator_Start_Cost[g,y])) for t in model.periods)
            Fuel_Cost_Tot += Num/((1+model.Discount_Rate)**y)
        return model.Total_Fuel_Cost_Act[s,g] == Fuel_Cost_Tot
       
     def Total_Fuel_Cost_NonAct(model,s,g):
        Fuel_Cost_Tot = 0
        for y in range(1, model.Years +1):
            Num = sum(((model.Generator_Full[s,y,g,t]*model.Generator_Nominal_Capacity_milp[g]*model.Generator_Marginal_Cost[g,y])+(model.Generator_Marginal_Cost_milp[g,y]*model.Generator_Energy_Partial[s,y,g,t])+(model.Generator_Partial[s,y,g,t]*model.Generator_Start_Cost[g,y])) for t in model.periods)
            Fuel_Cost_Tot += Num
        return model.Total_Fuel_Cost_NonAct[s,g] == Fuel_Cost_Tot
    elif Generator_Partial_Load == 0 and Fuel_Specific_Cost_Calculation == 0:
     def Total_Fuel_Cost_Act(model,s,g):
        Fuel_Cost_Tot = 0
        for y in range(1, model.Years +1):
            Num = sum(model.Generator_Energy_Total[s,y,g,t]*model.Generator_Marginal_Cost_1[g] for t in model.periods)
            Fuel_Cost_Tot += Num/((1+model.Discount_Rate)**y)
        return model.Total_Fuel_Cost_Act[s,g] == Fuel_Cost_Tot
       
     def Total_Fuel_Cost_NonAct(model,s,g):
        Fuel_Cost_Tot = 0
        for y in range(1, model.Years +1):
            Num = sum(model.Generator_Energy_Total[s,y,g,t]*model.Generator_Marginal_Cost_1[g] for t in model.periods)
            Fuel_Cost_Tot += Num
        return model.Total_Fuel_Cost_NonAct[s,g] == Fuel_Cost_Tot
    elif Generator_Partial_Load == 0 and Fuel_Specific_Cost_Calculation == 1:
     def Total_Fuel_Cost_Act(model,s,g):
        Fuel_Cost_Tot = 0
        for y in range(1, model.Years +1):
            Num = sum(model.Generator_Energy_Total[s,y,g,t]*model.Generator_Marginal_Cost[g,y] for t in model.periods)
            Fuel_Cost_Tot += Num/((1+model.Discount_Rate)**y)
        return model.Total_Fuel_Cost_Act[s,g] == Fuel_Cost_Tot
       
     def Total_Fuel_Cost_NonAct(model,s,g):
        Fuel_Cost_Tot = 0
        for y in range(1, model.Years +1):
            Num = sum(model.Generator_Energy_Total[s,y,g,t]*model.Generator_Marginal_Cost[g,y] for t in model.periods)
            Fuel_Cost_Tot += Num
        return model.Total_Fuel_Cost_NonAct[s,g] == Fuel_Cost_Tot
   
    # Fuel cell: discounted biogas cost = energy / (LHV x efficiency) x biogas price; with unit commitment plus heat-up biogas and start cost per module start
    def Total_Fuel_Cell_Fuel_Cost_Act(model,s,fc):
        Fuel_Cost_Tot = 0
        for y in range(1, model.Years + 1):
            # Fuel_Cell_Fuel_Specific_Start_Cost and Fuel_Cell_Fuel_LHV are both per m3 of raw biogas, so the
            # volumes below are m3 biogas and the biogas price is used directly.
            fuel_price = (model.Fuel_Cell_Fuel_Specific_Start_Cost[fc]
                          * ((1 + model.Fuel_Cell_Fuel_Specific_Cost_Rate[fc])**(y-1)))
            Num = sum(model.Fuel_Cell_Energy_Production[s,y,fc,t] * fuel_price /
                      (model.Fuel_Cell_Fuel_LHV[fc] * model.Fuel_Cell_Efficiency[fc]) for t in model.periods)
            if model.Fuel_Cell_Unit_Commitment == 1:                                  # start-up cost, only with unit commitment (MILP)
                start_gas = (model.Fuel_Cell_Startup_Fuel[fc]*model.Fuel_Cell_Nominal_Capacity_milp[fc]*fuel_price
                             /(model.Fuel_Cell_Fuel_LHV[fc]*model.Fuel_Cell_Efficiency[fc]))    # biogas burned heating up one module [USD per start]
                Num += sum(model.Fuel_Cell_Startup_Units[s,y,fc,t]*(start_gas + model.Fuel_Cell_Start_Cost[fc])
                           for t in model.periods)                                        # heat-up biogas + start cost (electricity consumed during start-up) per module start
            Fuel_Cost_Tot += Num / ((1 + model.Discount_Rate)**y)
        return model.Fuel_Cell_Total_Fuel_Cost_Act[s,fc] == Fuel_Cost_Tot

    # Fuel cell: same biogas and start-up cost, not discounted
    def Total_Fuel_Cell_Fuel_Cost_NonAct(model,s,fc):
        Fuel_Cost_Tot = 0
        for y in range(1, model.Years + 1):
            # Fuel_Cell_Fuel_Specific_Start_Cost and Fuel_Cell_Fuel_LHV are both per m3 of raw biogas, so the
            # volumes below are m3 biogas and the biogas price is used directly.
            fuel_price = (model.Fuel_Cell_Fuel_Specific_Start_Cost[fc]
                          * ((1 + model.Fuel_Cell_Fuel_Specific_Cost_Rate[fc])**(y-1)))
            Num = sum(model.Fuel_Cell_Energy_Production[s,y,fc,t] * fuel_price /
                      (model.Fuel_Cell_Fuel_LHV[fc] * model.Fuel_Cell_Efficiency[fc]) for t in model.periods)
            if model.Fuel_Cell_Unit_Commitment == 1:                                  # start-up cost, only with unit commitment (MILP)
                start_gas = (model.Fuel_Cell_Startup_Fuel[fc]*model.Fuel_Cell_Nominal_Capacity_milp[fc]*fuel_price
                             /(model.Fuel_Cell_Fuel_LHV[fc]*model.Fuel_Cell_Efficiency[fc]))    # biogas burned heating up one module [USD per start]
                Num += sum(model.Fuel_Cell_Startup_Units[s,y,fc,t]*(start_gas + model.Fuel_Cell_Start_Cost[fc])
                           for t in model.periods)                                        # heat-up biogas + start cost (electricity consumed during start-up) per module start
            Fuel_Cost_Tot += Num
        return model.Fuel_Cell_Total_Fuel_Cost_NonAct[s,fc] == Fuel_Cost_Tot

    def Total_Electricity_Cost_Act(model,s): 
        Electricity_Cost_Tot = 0
        for y in range(1, model.Years +1):
            if y >= model.Year_Grid_Connection:
                Num = sum(model.Energy_From_Grid[s,y,t]*model.Grid_Availability[s,y,t]*model.Grid_Purchased_El_Price/1000  for t in model.periods)
                Electricity_Cost_Tot += Num/((1+model.Discount_Rate)**y)
        return model.Total_Electricity_Cost_Act[s] == Electricity_Cost_Tot
       
    def Total_Electricity_Cost_NonAct(model,s): 
        Electricity_Cost_Tot = 0
        for y in range(1, model.Years +1):
            if y >= model.Year_Grid_Connection:
                Electricity_Cost_Tot += sum(model.Energy_From_Grid[s,y,t]*model.Grid_Availability[s,y,t]*model.Grid_Purchased_El_Price/1000  for t in model.periods)
        return model.Total_Electricity_Cost_NonAct[s] == Electricity_Cost_Tot
    
    def Total_Revenues_NonAct(model, s): 
        Revenues_Yearly = [0 for _ in model.years]
        for y in range(1, model.Years + 1):
            if y >= model.Year_Grid_Connection:
                Revenues_Yearly[y - 1] = sum(model.Energy_To_Grid[s, y, t] * model.Grid_Availability[s, y, t] * model.Grid_Sold_El_Price / 1000 for t in model.periods)
        return model.Total_Revenues_NonAct[s] == sum(Revenues_Yearly[y - 1] for y in model.years)

    def Total_Revenues_Act(model, s): 
        Revenues_Yearly = [0 for _ in model.years]
        for y in range(1, model.Years + 1):
            if y >= model.Year_Grid_Connection:
                Revenues_Yearly[y - 1] = sum(model.Energy_To_Grid[s, y, t] * model.Grid_Availability[s, y, t] * model.Grid_Sold_El_Price / 1000 for t in model.periods)
        return model.Total_Revenues_Act[s] == sum(Revenues_Yearly[y - 1] / ((1 + model.Discount_Rate) ** y) for y in model.years)
    
    def Battery_Replacement_Cost_Act(model,s):
        Battery_cost_in = [0 for y in model.years]
        Battery_cost_out = [0 for y in model.years]
        Battery_Yearly_cost = [0 for y in model.years]    
        for y in range(1,model.Years+1):    
            Battery_cost_in[y-1] = sum(model.Battery_Inflow[s,y,t]*model.Unitary_Battery_Replacement_Cost for t in model.periods)
            Battery_cost_out[y-1] = sum(model.Battery_Outflow[s,y,t]*model.Unitary_Battery_Replacement_Cost for t in model.periods)
            Battery_Yearly_cost[y-1] = Battery_cost_in[y-1] + Battery_cost_out[y-1]
        return model.Battery_Replacement_Cost_Act[s] == sum(Battery_Yearly_cost[y-1]/((1+model.Discount_Rate)**y) for y in model.years) 
        
    def Battery_Replacement_Cost_NonAct(model,s):
        Battery_cost_in = [0 for y in model.years]
        Battery_cost_out = [0 for y in model.years]
        Battery_Yearly_cost = [0 for y in model.years]    
        for y in range(1,model.Years+1):    
            Battery_cost_in[y-1] = sum(model.Battery_Inflow[s,y,t]*model.Unitary_Battery_Replacement_Cost for t in model.periods)
            Battery_cost_out[y-1] = sum(model.Battery_Outflow[s,y,t]*model.Unitary_Battery_Replacement_Cost for t in model.periods)
            Battery_Yearly_cost[y-1] = Battery_cost_in[y-1] + Battery_cost_out[y-1]
        return model.Battery_Replacement_Cost_NonAct[s] == sum(Battery_Yearly_cost[y-1] for y in model.years) 
    
    # Fuel cell: stack replacement: a new stack every Fuel_Cell_Stack_Lifetime years, costing a fraction of the investment cost (discounted)
    def FC_Replacement_Cost_Act(model):
        # A new stack is bought at the end of every Fuel_Cell_Stack_Lifetime years. Example: lifetime 8,
        # project 20 years: a new stack in year 8 and in year 16. The first stack is part of the investment
        # cost, and no stack is bought in the last year, as it would not be used any more.
        FC_Yearly_cost = [0 for y in model.years]                                            # Stack cost per project year [USD], 0 to start with.
        for fc in model.fuel_cell_types:
            for (y,ut) in model.years_steps:                                                 # y = project year, ut = investment step active in that year
                if y % model.Fuel_Cell_Stack_Lifetime[fc] == 0 and y < model.Years:          # y is exactly a multiple of the stack lifetime (8, 16, ...) and not the last year: a new stack in year y
                    FC_Yearly_cost[y-1] += (model.Fuel_Cell_Units[ut,fc]*model.Fuel_Cell_Nominal_Capacity_milp[fc] # Add to year y (position y-1): SOFC capacity in year y [W] (existing + new: the existing stack is treated as new at the start) * SOFC specific investment cost [USD/W] * fraction of the investment cost that is the stack [-]
                                            *model.Fuel_Cell_Specific_Investment_Cost[fc]
                                            *model.Fuel_Cell_Stack_Replacement_Fraction[fc])
        return model.FC_Replacement_Cost_Act == sum(FC_Yearly_cost[y-1]/((1+model.Discount_Rate)**y) for y in model.years) # Sum over all years, the cost of year y discounted to today by (1+r)^y [USD]

    # Fuel cell: same stack replacement cost, not discounted
    def FC_Replacement_Cost_NonAct(model):
        # Same stack costs per year as FC_Replacement_Cost_Act, but not discounted.
        FC_Yearly_cost = [0 for y in model.years]                                            # Stack cost per project year [USD], 0 to start with.
        for fc in model.fuel_cell_types:
            for (y,ut) in model.years_steps:
                if y % model.Fuel_Cell_Stack_Lifetime[fc] == 0 and y < model.Years:          # y is exactly a multiple of the stack lifetime (8, 16, ...) and not the last year: a new stack in year y
                    FC_Yearly_cost[y-1] += (model.Fuel_Cell_Units[ut,fc]*model.Fuel_Cell_Nominal_Capacity_milp[fc] # Add to year y (position y-1): SOFC capacity in year y [W] (existing + new: the existing stack is treated as new at the start) * SOFC specific investment cost [USD/W] * fraction of the investment cost that is the stack [-]
                                            *model.Fuel_Cell_Specific_Investment_Cost[fc]
                                            *model.Fuel_Cell_Stack_Replacement_Fraction[fc])
        return model.FC_Replacement_Cost_NonAct == sum(FC_Yearly_cost[y-1] for y in model.years) # Sum over all years, not discounted [USD]

    "Salvage Value"
    
    "Salvage Value"
    def Salvage_Value(model):   
        upgrade_years_list = [1 for i in range(len(model.steps))]
        s_dur = model.Step_Duration
        for i in range(1, len(model.steps)): 
            upgrade_years_list[i] = upgrade_years_list[i-1] + s_dur
        yu_tuples_list = [[] for i in model.years]
        for y in model.years:    
            for i in range(len(upgrade_years_list)-1):
                if y >= upgrade_years_list[i] and y < upgrade_years_list[i+1]:
                    yu_tuples_list[y-1] = (y, model.steps[i+1])        
                elif y >= upgrade_years_list[-1]:
                    yu_tuples_list[y-1] = (y, len(model.steps))          
        tup_list = [[] for i in range(len(model.steps)-1)]
        for i in range(0, len(model.steps) - 1):
            tup_list[i] = yu_tuples_list[s_dur*i + s_dur]
    
        if model.Steps_Number == 1:    
            SV_Ren_1 = sum(((model.RES_Units_milp[1,r]*model.RES_Nominal_Capacity[r])-model.RES_capacity[r])*model.RES_Specific_Investment_Cost[r] * (model.RES_Lifetime[r]-model.Years)/model.RES_Lifetime[r] / 
                            ((1 + model.Discount_Rate)**(model.Years)) for r in model.renewable_sources)+sum(model.RES_capacity[r]*model.RES_Specific_Investment_Cost[r] * (model.RES_Lifetime[r]-model.RES_years[r]-model.Years)/model.RES_Lifetime[r] / 
                            ((1 + model.Discount_Rate)**(model.Years)) for r in model.renewable_sources)        
            SV_Ren_2 = 0 
            SV_Ren_3 = 0    
            SV_Gen_1 = sum(((model.Generator_Units[1,g]*model.Generator_Nominal_Capacity_milp[g])-model.Generator_capacity[g])*model.Generator_Specific_Investment_Cost[g] * (model.Generator_Lifetime[g]-model.Years)/model.Generator_Lifetime[g] / 
                            ((1 + model.Discount_Rate)**(model.Years)) for g in model.generator_types)+sum(model.Generator_capacity[g]*model.Generator_Specific_Investment_Cost[g] * (model.Generator_Lifetime[g]-model.GEN_years[g]-model.Years)/model.Generator_Lifetime[g] / 
                            ((1 + model.Discount_Rate)**(model.Years)) for g in model.generator_types)        
            SV_Gen_2 = 0
            SV_Gen_3 = 0
            # Fuel cell: salvage value of the fuel cell without its stack, same rule as the genset (SV_FC_1/2/3 per investment step)
            SV_FC_1 = sum(((model.Fuel_Cell_Units[1,fc]*model.Fuel_Cell_Nominal_Capacity_milp[fc])-model.Fuel_Cell_capacity[fc])*model.Fuel_Cell_Specific_Investment_Cost[fc]*(1-model.Fuel_Cell_Stack_Replacement_Fraction[fc]) * (model.Fuel_Cell_Lifetime[fc]-model.Years)/model.Fuel_Cell_Lifetime[fc] /   # Without the stack fraction: the stack does not last Fuel_Cell_Lifetime, see SV_FC_Stack
                            ((1 + model.Discount_Rate)**(model.Years)) for fc in model.fuel_cell_types)+sum(model.Fuel_Cell_capacity[fc]*model.Fuel_Cell_Specific_Investment_Cost[fc]*(1-model.Fuel_Cell_Stack_Replacement_Fraction[fc]) * (model.Fuel_Cell_Lifetime[fc]-model.Fuel_Cell_years[fc]-model.Years)/model.Fuel_Cell_Lifetime[fc] / 
                            ((1 + model.Discount_Rate)**(model.Years)) for fc in model.fuel_cell_types)        
            SV_FC_2 = 0
            SV_FC_3 = 0
            SV_Grid = model.Grid_Distance*model.Grid_Connection_Cost*model.Grid_Connection / ((1 + model.Discount_Rate)**(model.Years - model.Year_Grid_Connection)) 
    
        if model.Steps_Number == 2:    
            yt_last_up = upgrade_years_list[1]       
            SV_Ren_1 = sum(((model.RES_Units_milp[1,r]*model.RES_Nominal_Capacity[r])-model.RES_capacity[r])*model.RES_Specific_Investment_Cost[r] * (model.RES_Lifetime[r]-model.Years)/model.RES_Lifetime[r] / 
                            ((1 + model.Discount_Rate)**(model.Years)) for r in model.renewable_sources)+sum(model.RES_capacity[r]*model.RES_Specific_Investment_Cost[r] * (model.RES_Lifetime[r]-model.RES_years[r]-model.Years)/model.RES_Lifetime[r] / 
                            ((1 + model.Discount_Rate)**(model.Years)) for r in model.renewable_sources)
            SV_Ren_2 = sum((model.RES_Units_milp[2,r]-model.RES_Units_milp[1,r])*model.RES_Nominal_Capacity[r]*model.RES_Specific_Investment_Cost[r] * (model.RES_Lifetime[r]+(yt_last_up-1)-model.Years)/model.RES_Lifetime[r] / 
                            ((1 + model.Discount_Rate)**(model.Years)) for r in model.renewable_sources)        
            SV_Ren_3 = 0    
            SV_Gen_1 = sum(((model.Generator_Units[1,g]*model.Generator_Nominal_Capacity_milp[g])-model.Generator_capacity[g])*model.Generator_Specific_Investment_Cost[g] * (model.Generator_Lifetime[g]-model.Years)/model.Generator_Lifetime[g] / 
                            ((1 + model.Discount_Rate)**(model.Years)) for g in model.generator_types)+sum(model.Generator_capacity[g]*model.Generator_Specific_Investment_Cost[g] * (model.Generator_Lifetime[g]-model.GEN_years[g]-model.Years)/model.Generator_Lifetime[g] / 
                            ((1 + model.Discount_Rate)**(model.Years)) for g in model.generator_types)        
            SV_Gen_2 = sum((model.Generator_Units[2,g]-model.Generator_Units[1,g])*model.Generator_Nominal_Capacity_milp[g]*model.Generator_Specific_Investment_Cost[g] * (model.Generator_Lifetime[g]+(yt_last_up-1)-model.Years)/model.Generator_Lifetime[g] / 
                            ((1 + model.Discount_Rate)**(model.Years)) for g in model.generator_types)
            SV_Gen_3 = 0
            # Fuel cell: salvage value of the fuel cell without its stack, same rule as the genset (SV_FC_1/2/3 per investment step)
            SV_FC_1 = sum(((model.Fuel_Cell_Units[1,fc]*model.Fuel_Cell_Nominal_Capacity_milp[fc])-model.Fuel_Cell_capacity[fc])*model.Fuel_Cell_Specific_Investment_Cost[fc]*(1-model.Fuel_Cell_Stack_Replacement_Fraction[fc]) * (model.Fuel_Cell_Lifetime[fc]-model.Years)/model.Fuel_Cell_Lifetime[fc] /   # Without the stack fraction: the stack does not last Fuel_Cell_Lifetime, see SV_FC_Stack
                            ((1 + model.Discount_Rate)**(model.Years)) for fc in model.fuel_cell_types)+sum(model.Fuel_Cell_capacity[fc]*model.Fuel_Cell_Specific_Investment_Cost[fc]*(1-model.Fuel_Cell_Stack_Replacement_Fraction[fc]) * (model.Fuel_Cell_Lifetime[fc]-model.Fuel_Cell_years[fc]-model.Years)/model.Fuel_Cell_Lifetime[fc] / 
                            ((1 + model.Discount_Rate)**(model.Years)) for fc in model.fuel_cell_types)        
            SV_FC_2 = sum((model.Fuel_Cell_Units[2,fc]-model.Fuel_Cell_Units[1,fc])*model.Fuel_Cell_Nominal_Capacity_milp[fc]*model.Fuel_Cell_Specific_Investment_Cost[fc]*(1-model.Fuel_Cell_Stack_Replacement_Fraction[fc]) * (model.Fuel_Cell_Lifetime[fc]+(yt_last_up-1)-model.Years)/model.Fuel_Cell_Lifetime[fc] /   # Without the stack fraction: the stack does not last Fuel_Cell_Lifetime, see SV_FC_Stack
                            ((1 + model.Discount_Rate)**(model.Years)) for fc in model.fuel_cell_types)
            SV_FC_3 = 0
            SV_Grid = model.Grid_Distance*model.Grid_Connection_Cost*model.Grid_Connection / ((1 + model.Discount_Rate)**(model.Years - model.Year_Grid_Connection)) 
            
        if model.Steps_Number > 2:
            tup_list_2 = [[] for i in range(len(model.steps)-2)]
            for i in range(len(model.steps) - 2):
                tup_list_2[i] = yu_tuples_list[s_dur*i + s_dur]
            yt_last_up = upgrade_years_list[-1]
            ut_last_up = tup_list[-1][1]    
            ut_seclast_up = tup_list[-2][1]
    
            SV_Ren_1 = sum(((model.RES_Units_milp[1,r]*model.RES_Nominal_Capacity[r])-model.RES_capacity[r])*model.RES_Specific_Investment_Cost[r] * (model.RES_Lifetime[r]-model.Years)/model.RES_Lifetime[r] / 
                            ((1 + model.Discount_Rate)**(model.Years)) for r in model.renewable_sources)+sum(model.RES_capacity[r]*model.RES_Specific_Investment_Cost[r] * (model.RES_Lifetime[r]-model.RES_years[r]-model.Years)/model.RES_Lifetime[r] / 
                            ((1 + model.Discount_Rate)**(model.Years)) for r in model.renewable_sources)    
            SV_Ren_2 = sum((model.RES_Units_milp[ut_last_up,r] - model.RES_Units_milp[ut_seclast_up,r])*model.RES_Nominal_Capacity[r]*model.RES_Specific_Investment_Cost[r] * (model.RES_Lifetime[r]+(yt_last_up-1)-model.Years)/model.RES_Lifetime[r] / 
                            ((1 + model.Discount_Rate)**(model.Years)) for r in model.renewable_sources)
            SV_Ren_3 = sum(sum((model.RES_Units_milp[ut,r] - model.RES_Units_milp[ut-1,r])*model.RES_Nominal_Capacity[r]*model.RES_Specific_Investment_Cost[r] * (model.RES_Lifetime[r]+(yt-1)-model.Years)/model.RES_Lifetime[r] / 
                            ((1+model.Discount_Rate)**model.Years) for (yt,ut) in tup_list_2) for r in model.renewable_sources)        
            SV_Gen_1 = sum(((model.Generator_Units[1,g]*model.Generator_Nominal_Capacity_milp[g])-model.Generator_capacity[g])*model.Generator_Specific_Investment_Cost[g] * (model.Generator_Lifetime[g]-model.Years)/model.Generator_Lifetime[g] / 
                            ((1 + model.Discount_Rate)**(model.Years)) for g in model.generator_types)+sum(model.Generator_capacity[g]*model.Generator_Specific_Investment_Cost[g] * (model.Generator_Lifetime[g]-model.GEN_years[g]-model.Years)/model.Generator_Lifetime[g] / 
                            ((1 + model.Discount_Rate)**(model.Years)) for g in model.generator_types)
            SV_Gen_2 = sum((model.Generator_Units[ut_last_up,g] - model.Generator_Units[ut_seclast_up,g])*model.Generator_Nominal_Capacity_milp[g]*model.Generator_Specific_Investment_Cost[g] * (model.Generator_Lifetime[g]+(yt_last_up-1)-model.Years)/model.Generator_Lifetime[g] / 
                            ((1 + model.Discount_Rate)**(model.Years)) for g in model.generator_types)
            SV_Gen_3 = sum(sum((model.Generator_Units[ut,g] - model.Generator_Units[ut-1,g])*model.Generator_Nominal_Capacity_milp[g]*model.Generator_Specific_Investment_Cost[g] * (model.Generator_Lifetime[g]+(yt-1)-model.Years)/model.Generator_Lifetime[g] / 
                            ((1+model.Discount_Rate)**model.Years) for (yt,ut) in tup_list_2) for g in model.generator_types)
            # Fuel cell: salvage value of the fuel cell without its stack, same rule as the genset (SV_FC_1/2/3 per investment step)
            SV_FC_1 = sum(((model.Fuel_Cell_Units[1,fc]*model.Fuel_Cell_Nominal_Capacity_milp[fc])-model.Fuel_Cell_capacity[fc])*model.Fuel_Cell_Specific_Investment_Cost[fc]*(1-model.Fuel_Cell_Stack_Replacement_Fraction[fc]) * (model.Fuel_Cell_Lifetime[fc]-model.Years)/model.Fuel_Cell_Lifetime[fc] /   # Without the stack fraction: the stack does not last Fuel_Cell_Lifetime, see SV_FC_Stack
                            ((1 + model.Discount_Rate)**(model.Years)) for fc in model.fuel_cell_types)+sum(model.Fuel_Cell_capacity[fc]*model.Fuel_Cell_Specific_Investment_Cost[fc]*(1-model.Fuel_Cell_Stack_Replacement_Fraction[fc]) * (model.Fuel_Cell_Lifetime[fc]-model.Fuel_Cell_years[fc]-model.Years)/model.Fuel_Cell_Lifetime[fc] / 
                            ((1 + model.Discount_Rate)**(model.Years)) for fc in model.fuel_cell_types)
            SV_FC_2 = sum((model.Fuel_Cell_Units[ut_last_up,fc] - model.Fuel_Cell_Units[ut_seclast_up,fc])*model.Fuel_Cell_Nominal_Capacity_milp[fc]*model.Fuel_Cell_Specific_Investment_Cost[fc]*(1-model.Fuel_Cell_Stack_Replacement_Fraction[fc]) * (model.Fuel_Cell_Lifetime[fc]+(yt_last_up-1)-model.Years)/model.Fuel_Cell_Lifetime[fc] /   # Without the stack fraction: the stack does not last Fuel_Cell_Lifetime, see SV_FC_Stack
                            ((1 + model.Discount_Rate)**(model.Years)) for fc in model.fuel_cell_types)
            SV_FC_3 = sum(sum((model.Fuel_Cell_Units[ut,fc] - model.Fuel_Cell_Units[ut-1,fc])*model.Fuel_Cell_Nominal_Capacity_milp[fc]*model.Fuel_Cell_Specific_Investment_Cost[fc]*(1-model.Fuel_Cell_Stack_Replacement_Fraction[fc]) * (model.Fuel_Cell_Lifetime[fc]+(yt-1)-model.Years)/model.Fuel_Cell_Lifetime[fc] /   # Without the stack fraction: the stack does not last Fuel_Cell_Lifetime, see SV_FC_Stack
                            ((1+model.Discount_Rate)**model.Years) for (yt,ut) in tup_list_2) for fc in model.fuel_cell_types)
            SV_Grid = model.Grid_Distance*model.Grid_Connection_Cost*model.Grid_Connection / ((1 + model.Discount_Rate)**(model.Years - model.Year_Grid_Connection))

        # Fuel cell: salvage value of the stack in place at the end, by its unused stack life
        # The stack bought last is only partly used when the project ends; its unused part is counted as
        # salvage value, like the other components. Example: project 20 years, stack lifetime 8: the stack
        # bought in year 16 is used in years 17-20, so 4 of its 8 years are left: 4/8 of the stack cost.
        SV_FC_Stack = 0                                                                      # Salvage value of the last stack, summed over the fuel cell types; SV_FC_1/2/3 above cover the rest of the SOFC
        for fc in model.fuel_cell_types:
            Stack_Lifetime = model.Fuel_Cell_Stack_Lifetime[fc]                              # Years between stack replacements
            Last_Stack_Year = ((model.Years-1)//Stack_Lifetime)*Stack_Lifetime               # Year the last stack was bought: the last multiple of the lifetime before the final year (16 in the example), or 0 if no new stack was bought (the first stack)
            Unused_Life = (Last_Stack_Year+Stack_Lifetime-model.Years)/Stack_Lifetime        # Part of its life left at the end: it lasts until Last_Stack_Year + lifetime, the project ends at Years. Example: (16+8-20)/8 = 4/8
            SV_FC_Stack += (model.Fuel_Cell_Units[len(model.steps),fc]*model.Fuel_Cell_Nominal_Capacity_milp[fc] # SOFC capacity in the last investment step [W], existing + new
                            *model.Fuel_Cell_Specific_Investment_Cost[fc]                    #   x SOFC investment cost [USD/W]
                            *model.Fuel_Cell_Stack_Replacement_Fraction[fc]                  #   x fraction of the investment cost that is the stack [-]
                            *Unused_Life                                                     #   x unused part of its life [-]
                            /((1+model.Discount_Rate)**model.Years))                         #   discounted from the end of the project, like the other salvage values

        if model.Model_Components == 0 or model.Model_Components == 2:
           return model.Salvage_Value == SV_Ren_1 + SV_Gen_1 + SV_Ren_2 + SV_Gen_2 + SV_Ren_3 + SV_Gen_3 + SV_Grid + model.Fuel_Cell_Connection*(SV_FC_1 + SV_FC_2 + SV_FC_3 + SV_FC_Stack)
        if model.Model_Components == 1:
           return model.Salvage_Value == SV_Ren_1 + SV_Ren_2 + SV_Ren_3 + SV_Grid + model.Fuel_Cell_Connection*(SV_FC_1 + SV_FC_2 + SV_FC_3 + SV_FC_Stack)
    
    #%% Electricity balance constraints
    def BESS_Capacity(model,ut): #Minimum battery capacity 
        return model.Battery_Units[1]*model.Battery_Nominal_Capacity_milp >= model.Battery_capacity
    
    def GEN_Capacity(model,ut,g): #Minimum generator capacity
        return model.Generator_Units[1,g]*model.Generator_Nominal_Capacity_milp[g] >= model.Generator_capacity[g]

    # Fuel cell: brownfield: installed capacity at least the existing fuel cell capacity
    def FC_Capacity(model,ut,fc): #Minimum fuel-cell capacity
        return model.Fuel_Cell_Units[1,fc]*model.Fuel_Cell_Nominal_Capacity_milp[fc] >= model.Fuel_Cell_capacity[fc]
    
    def RES_Capacity(model,s,yt,ut,r,t): #Minimum RES energy production
        return model.RES_Energy_Production[s,yt,r,t] >= model.RES_Unit_Energy_Production[s,r,t]*model.RES_Inverter_Efficiency[r]* (model.RES_capacity[r] / model.RES_Nominal_Capacity[r])
    
    def Energy_balance(model,s,yt,ut,t): # Energy balance
        Foo = []
        for r in model.renewable_sources:
            Foo.append((s,yt,r,t))    
        Total_Renewable_Energy = sum(model.RES_Energy_Production[j] for j in Foo)    
        foo=[]
        for g in model.generator_types:
            foo.append((s,yt,g,t))    
        Total_Generator_Energy = sum(model.Generator_Energy_Total[i] for i in foo)
        # Fuel cell: its output is added as a supply in the energy balance
        foo_fc=[]
        for fc in model.fuel_cell_types:
            foo_fc.append((s,yt,fc,t))
        Total_Fuel_Cell_Energy = model.Fuel_Cell_Connection * sum(model.Fuel_Cell_Energy_Production[j] for j in foo_fc)
        if model.Grid_Connection == 1:
            En_From_Grid = model.Energy_From_Grid[s,yt,t]*model.Grid_Availability[s,yt,t]
            if model.Grid_Connection_Type == 0:
                En_To_Grid = model.Energy_To_Grid[s,yt,t]*model.Grid_Availability[s,yt,t]
            else: En_To_Grid = 0
        else:
            En_From_Grid = 0
            En_To_Grid = 0
        
        if model.Model_Components == 0:
            return model.Energy_Demand[s,yt,t] == (Total_Renewable_Energy 
                                                   + Total_Generator_Energy
                                                   + Total_Fuel_Cell_Energy
                                                   + En_From_Grid
                                                   - En_To_Grid 
                                                   - model.Battery_Inflow[s,yt,t] 
                                                   + model.Battery_Outflow[s,yt,t] 
                                                   + model.Lost_Load[s,yt,t]  
                                                   - model.Energy_Curtailment[s,yt,t] )     
        if model.Model_Components == 1:
            return model.Energy_Demand[s,yt,t] == (Total_Renewable_Energy 
                                                   + Total_Fuel_Cell_Energy
                                                   + En_From_Grid
                                                   - En_To_Grid 
                                                   - model.Battery_Inflow[s,yt,t] 
                                                   + model.Battery_Outflow[s,yt,t] 
                                                   + model.Lost_Load[s,yt,t]  
                                                   - model.Energy_Curtailment[s,yt,t] )    
        if model.Model_Components == 2:
            return model.Energy_Demand[s,yt,t] == (Total_Renewable_Energy 
                                                   + Total_Generator_Energy
                                                   + Total_Fuel_Cell_Energy
                                                   + En_From_Grid
                                                   - En_To_Grid 
                                                   + model.Lost_Load[s,yt,t]  
                                                   - model.Energy_Curtailment[s,yt,t] )     
    
    def Maximum_Energy_Curtailment(model,s,yt,ut,t):
        return model.Energy_Curtailment[s,yt,t] <= sum(
            model.RES_Energy_Production[s,yt,r,t] for r in model.renewable_sources
        )

    "Renewable Energy Sources constraints"
    def Renewable_Energy(model,s,yt,ut,r,t): # Energy output of the solar panels
        return model.RES_Energy_Production[s,yt,r,t] == model.RES_Unit_Energy_Production[s,r,t]*model.RES_Inverter_Efficiency[r]*model.RES_Units_milp[ut,r]
    
    def Renewable_Energy_Penetration(model,ut):    
        upgrade_years_list = [1 for i in range(len(model.steps))]
        s_dur = model.Step_Duration
        for i in range(1, len(model.steps)): 
            upgrade_years_list[i] = upgrade_years_list[i-1] + s_dur
        yu_tuples_list = [0 for i in model.years]
        if model.Steps_Number == 1:
            for y in model.years:        
                yu_tuples_list[y-1] = (y, 1)
        else:    
            for y in model.years:        
                for i in range(len(upgrade_years_list)-1):
                    if y >= upgrade_years_list[i] and y < upgrade_years_list[i+1]:
                        yu_tuples_list[y-1] = (y, model.steps[i+1])            
                    elif y >= upgrade_years_list[-1]:
                        yu_tuples_list[y-1] = (y, len(model.steps))       
        years_list = []
        for i in yu_tuples_list:
            if i[1]==ut:
                years_list += [i[0]]            
        Foo=[]
        for s in range(1, model.Scenarios + 1):
            for y in years_list:
                for g in range(1, model.Generator_Types+1):
                    for t in range(1,model.Periods+1):
                        Foo.append((s,y,g,t))                        
        foo=[]
        for s in range(1, model.Scenarios + 1):
            for y in years_list:
                for r in range(1, model.RES_Sources+1):
                    for t in range(1,model.Periods+1):
                        foo.append((s,y,r,t))        
        goo=[]
        for s in range(1, model.Scenarios + 1):
            for y in years_list:
                    for t in range(1,model.Periods+1):
                        goo.append((s,y,t))
        # Fuel cell: its output counts as non-renewable energy in the minimum renewable penetration, could be changed to renewable if the fuel is biogas and this variable wants to be assessed.
        ffc=[]
        for s in range(1, model.Scenarios + 1):
            for y in years_list:
                for fc in range(1, model.Fuel_Cell_Types+1):
                    for t in range(1,model.Periods+1):
                        ffc.append((s,y,fc,t))
                        
        E_gen = sum(model.Generator_Energy_Total[s,y,g,t]*model.Scenario_Weight[s]
                    for s,y,g,t in Foo)
        E_ren = sum(model.RES_Energy_Production[s,y,r,t]*model.Scenario_Weight[s]
                    for s,y,r,t in foo)
        E_fc = model.Fuel_Cell_Connection * sum(model.Fuel_Cell_Energy_Production[s,y,fc,t]*model.Scenario_Weight[s]
                    for s,y,fc,t in ffc)
        if model.Grid_Connection == 1:
            E_From_Grid = sum(model.Energy_From_Grid[s,y,t]*model.Grid_Availability[s,y,t]*model.Scenario_Weight[s]
                    for s,y,t in goo)
        else: E_From_Grid = 0
 
        return  (1 - model.Renewable_Penetration)*E_ren >= model.Renewable_Penetration*(E_gen  + E_From_Grid + E_fc)   
    
    def Renewables_Min_Step_Units(model,yt,ut,r):
        if ut > 1:
            return model.RES_Units_milp[ut,r] >= model.RES_Units_milp[ut-1,r]
        elif ut == 1:
            return model.RES_Units_milp[ut,r] == model.RES_Units_milp[ut,r]
            
    "Maximum land use constraint for Renewables"
    def Renewables_Max_Land_Use(model,ut):
        return  (sum((model.RES_existing_area[r] + (model.RES_Units_milp[ut,r]*model.RES_Nominal_Capacity[r]*(model.RES_Specific_Area[r]/1000))) for r in model.renewable_sources)) <= model.Renewables_Total_Area
    
    
    "Battery Energy Storage constraints"
    def State_of_Charge(model,s,yt,ut,t): # State of Charge of the battery
        if t==1 and yt==1: # The state of charge (State_Of_Charge) for the period 0 is equal to the Battery size.
            return model.Battery_SOC[s,yt,t] == model.Battery_Units[ut]*model.Battery_Nominal_Capacity_milp*model.Battery_Initial_SOC - model.Battery_Outflow[s,yt,t]/model.Battery_Discharge_Battery_Efficiency + model.Battery_Inflow[s,yt,t]*model.Battery_Charge_Battery_Efficiency
        if t==1 and yt!=1:
            return model.Battery_SOC[s,yt,t] == model.Battery_SOC[s,yt-1,model.Periods] - model.Battery_Outflow[s,yt,t]/model.Battery_Discharge_Battery_Efficiency + model.Battery_Inflow[s,yt,t]*model.Battery_Charge_Battery_Efficiency
        else:  
            return model.Battery_SOC[s,yt,t] == model.Battery_SOC[s,yt,t-1] - model.Battery_Outflow[s,yt,t]/model.Battery_Discharge_Battery_Efficiency + model.Battery_Inflow[s,yt,t]*model.Battery_Charge_Battery_Efficiency    
    
    def Maximum_Charge(model,s,yt,ut,t): # Maximun state of charge of the Battery
        return model.Battery_SOC[s,yt,t] <= model.Battery_Units[ut]*model.Battery_Nominal_Capacity_milp
    
    def Minimum_Charge(model,s,yt,ut,t): # Minimun state of charge
        return model.Battery_SOC[s,yt,t] >= model.Battery_Units[ut]*model.Battery_Nominal_Capacity_milp*(1-model.Battery_Depth_of_Discharge)
    
    def Max_Power_Battery_Charge(model,ut): 
        return model.Battery_Maximum_Charge_Power[ut] == (model.Battery_Units[ut]*model.Battery_Nominal_Capacity_milp)/model.Maximum_Battery_Charge_Time
    
    def Max_Power_Battery_Discharge(model,ut):
        return model.Battery_Maximum_Discharge_Power[ut] == (model.Battery_Units[ut]*model.Battery_Nominal_Capacity_milp)/model.Maximum_Battery_Discharge_Time
    
    def Max_Bat_in(model,s,yt,ut,t): # Minimun flow of energy for the charge fase
        return model.Battery_Inflow[s,yt,t] <= model.Battery_Maximum_Charge_Power[ut]*model.Delta_Time
    
    def Max_Bat_out(model,s,yt,ut,t): # Minimum flow of energy for the discharge fase
        return model.Battery_Outflow[s,yt,t] <= model.Energy_Demand[s,yt,t]
        
    def Battery_Min_Capacity(model,ut):    
        return   model.Battery_Units[ut]*model.Battery_Nominal_Capacity_milp >= model.Battery_Min_Capacity[ut]
    
    def Battery_Min_Step_Capacity(model,yt,ut):    
        if ut > 1:
            return model.Battery_Units[ut] >= model.Battery_Units[ut-1]
        elif ut == 1:
            return model.Battery_Units[ut] == model.Battery_Units[ut]
        
    def Battery_Single_Flow_Discharge(model,s,yt,ut,t):
        return   model.Battery_Outflow[s,yt,t] <= model.Single_Flow_BESS[s,yt,t]*model.Battery_Maximum_Discharge_Power[ut]*model.Delta_Time
    
    def Battery_Single_Flow_Charge(model,s,yt,ut,t):
        return   model.Battery_Inflow[s,yt,t] <= (1-model.Single_Flow_BESS[s,yt,t])*model.Battery_Maximum_Charge_Power[ut]*model.Delta_Time
        
    "Diesel generator constraints"
    if Generator_Partial_Load:   #is True or 1.0
     def Minimum_Generator_Energy_Partial(model,s,yt,ut,g,t): 
        return model.Generator_Energy_Partial[s,yt,g,t] >= (model.Generator_Nominal_Capacity_milp[g]*model.Generator_Min_output[g]*model.Delta_Time)*model.Generator_Partial[s,yt,g,t]
    
     def Maximum_Generator_Energy_Partial(model,s,yt,ut,g,t): 
        return model.Generator_Energy_Partial[s,yt,g,t] <= model.Generator_Nominal_Capacity_milp[g]*model.Generator_Partial[s,yt,g,t]*model.Delta_Time
    
     def Maximum_Generator_Energy_Total_1(model,s,yt,ut,g,t):
        return model.Generator_Energy_Total[s,yt,g,t] <= model.Generator_Nominal_Capacity_milp[g]*model.Generator_Units[ut,g]*model.Delta_Time
    
     def Maximum_Generator_Energy_Total_2(model,s,yt,ut,g,t):
        return model.Generator_Energy_Total[s,yt,g,t] <= model.Energy_Demand[s,yt,t]*model.Delta_Time
    
     def Generator_Energy_Total(model,s,yt,ut,g,t):
        return model.Generator_Energy_Total[s,yt,g,t] == (model.Generator_Full[s,yt,g,t]*model.Generator_Nominal_Capacity_milp[g]) + model.Generator_Energy_Partial[s,yt,g,t]
    
     def Generator_Units_Total(model,s,yt,ut,g,t):
        return model.Generator_Units[ut,g] == model.Generator_Full[s,yt,g,t] + model.Generator_Partial[s,yt,g,t]
    else: #False, 0.0
     def Maximum_Generator_Energy_Total_1(model,s,yt,ut,g,t):
        return model.Generator_Energy_Total[s,yt,g,t] <= model.Generator_Nominal_Capacity_milp[g]*model.Generator_Units[ut,g]*model.Delta_Time
    
     def Maximum_Generator_Energy_Total_2(model,s,yt,ut,g,t): 
        return model.Generator_Energy_Total[s,yt,g,t] <= model.Energy_Demand[s,yt,t]*model.Delta_Time
    
    def Generator_Min_Step_Capacity(model,yt,ut,g):
        if ut > 1:
            return model.Generator_Units[ut,g] >= model.Generator_Units[ut-1,g]
        elif ut ==1:
            return model.Generator_Units[ut,g] == model.Generator_Units[ut,g]

    "Fuel cell constraints"
    # Fuel cell: output per hour <= installed modules x module size
    def Maximum_Fuel_Cell_Energy(model,s,yt,ut,fc,t):
        return model.Fuel_Cell_Energy_Production[s,yt,fc,t] <= model.Fuel_Cell_Units[ut,fc]*model.Fuel_Cell_Nominal_Capacity_milp[fc]*model.Delta_Time

    # Fuel cell: MILP without unit commitment: the modules cannot switch off, so the output is at least the minimum load of all installed modules
    def Minimum_Fuel_Cell_Energy(model,s,yt,ut,fc,t):
        """Without unit commitment (Fuel_Cell_Unit_Commitment = 0) the online modules are not used, so the modules
        cannot switch off: all installed modules always run between their minimum load (Fuel_Cell_Min_output)
        and 100% of their capacity."""
        return model.Fuel_Cell_Energy_Production[s,yt,fc,t] >= (
            model.Fuel_Cell_Units[ut,fc]
            * model.Fuel_Cell_Nominal_Capacity_milp[fc]
            * model.Fuel_Cell_Min_output[fc]
            * model.Delta_Time
        )

    # Fuel cell: MILP with unit commitment: modules online <= modules installed
    def Fuel_Cell_Online_Units_Limit(model,s,yt,ut,fc,t):
        """Only installed fuel-cell modules can be committed online."""
        return model.Fuel_Cell_Online_Units[s,yt,fc,t] <= model.Fuel_Cell_Units[ut,fc]

    # Fuel cell: MILP with unit commitment: output <= online modules x module size (100% load)
    def Maximum_Fuel_Cell_Online_Energy(model,s,yt,ut,fc,t):
        """Online FC modules may produce at most 100% of their rated energy."""
        return model.Fuel_Cell_Energy_Production[s,yt,fc,t] <= (
            model.Fuel_Cell_Online_Units[s,yt,fc,t]
            * model.Fuel_Cell_Nominal_Capacity_milp[fc]
            * model.Delta_Time
        )

    # Fuel cell: MILP with unit commitment: output >= online modules x minimum load, so a module is either off or between Min_output and 100%
    def Minimum_Fuel_Cell_Online_Energy(model,s,yt,ut,fc,t):
        """Online FC modules must produce at least their minimum output fraction."""
        return model.Fuel_Cell_Energy_Production[s,yt,fc,t] >= (
            model.Fuel_Cell_Online_Units[s,yt,fc,t]
            * model.Fuel_Cell_Nominal_Capacity_milp[fc]
            * model.Fuel_Cell_Min_output[fc]
            * model.Delta_Time
        )

    # Fuel cell: installed modules cannot shrink from one investment step to the next, like the genset
    def Fuel_Cell_Min_Step_Capacity(model,yt,ut,fc):
        if ut > 1:
            return model.Fuel_Cell_Units[ut,fc] >= model.Fuel_Cell_Units[ut-1,fc]
        elif ut == 1:
            return model.Fuel_Cell_Units[ut,fc] == model.Fuel_Cell_Units[ut,fc]

    # Fuel cell: MILP unit commitment: counts module starts (online now - online before), used for the start cost and heat-up biogas
    def Fuel_Cell_Startup_Definition(model, s, yt, ut, fc, t):
        """SOFC start-up detection, part of unit commitment (MILP only, Fuel_Cell_Unit_Commitment = 1).
        Without unit commitment the modules cannot switch off (Minimum_Fuel_Cell_Energy), so there are no starts.

            Fuel_Cell_Startup_Units[t] >= Fuel_Cell_Online_Units[t] - Fuel_Cell_Online_Units[t-1]

        Every counted start costs heat-up biogas (Fuel_Cell_Startup_Fuel) and a start cost
        (Fuel_Cell_Start_Cost). Both are added to the fuel-cell costs of that year in
        Total_Fuel_Cell_Fuel_Cost_Act, so they are part of the yearly variable costs that the optimisation
        minimises.
        """
        P = int(model.Periods())                                          # number of hours in one year
        if t == 1 and yt == 1:                                            # first hour of the project:
            online_prev = model.Fuel_Cell_Initial_Online[fc]              #   modules online before the start (input)
        elif t == 1:                                                      # first hour of a later year:
            online_prev = model.Fuel_Cell_Online_Units[s, yt - 1, fc, P]  #   last hour of the previous year
        else:                                                             # any other hour:
            online_prev = model.Fuel_Cell_Online_Units[s, yt, fc, t - 1]  #   previous hour of current year
        return model.Fuel_Cell_Startup_Units[s, yt, fc, t] >= (           # starts in hour t must be at least
            model.Fuel_Cell_Online_Units[s, yt, fc, t] - online_prev      #   the change in online modules
        )

    # Fuel cell: MILP unit commitment: counts module shutdowns, only for the minimum down-time (switched off in Model_Resolution)
    def Fuel_Cell_Shutdown_Definition(model, s, yt, ut, fc, t):
        """SOFC shutdown detection, part of unit commitment (MILP only).

            Fuel_Cell_Shutdown_Units[t] >= Fuel_Cell_Online_Units[t-1] - Fuel_Cell_Online_Units[t]

        A shutdown has no cost, so unlike the start-ups this variable is not part of the total yearly
        variable costs.
        """

        P = int(model.Periods())                                          # number of hours in one year
        if t == 1 and yt == 1:                                            # first hour of the project:
            online_prev = model.Fuel_Cell_Initial_Online[fc]              #   modules online before the start (input)
        elif t == 1:                                                      # first hour of a later year:
            online_prev = model.Fuel_Cell_Online_Units[s, yt - 1, fc, P]  #   last hour of the previous year
        else:                                                             # any other hour:
            online_prev = model.Fuel_Cell_Online_Units[s, yt, fc, t - 1]  #   previous hour of current year
        return model.Fuel_Cell_Shutdown_Units[s, yt, fc, t] >= (          # shutdowns in hour t must be at least
            online_prev - model.Fuel_Cell_Online_Units[s, yt, fc, t]      #   the drop in online modules
        )

    # Fuel cell: MILP unit commitment: a started module stays online Fuel_Cell_Min_Up_Time hours (switched off in Model_Resolution)
    def Fuel_Cell_Min_Up_Time(model, s, yt, ut, fc, t):
        """Minimum up-time of a started SOFC module, part of unit commitment (MILP only). It uses
        the start-ups counted by Fuel_Cell_Startup_Definition.

            Online[t] >= Startup[t] + Startup[t-1] + ... + Startup[t-(MUT-1)]

        In every hour t, the module starts of the last MUT hours (hour t included) are counted.
        The number of online modules cannot drop below this count, so a started module cannot
        shut down during its MUT hours. After that, its start leaves the count and it can
        shut down. Modules are counted, not tracked individually.

        Hour 1 of a year looks back into the last hours of the previous year. Before hour 1 of
        year 1 there are no starts to count, so the count is shorter there.
        """
        mut = int(model.Fuel_Cell_Min_Up_Time[fc])  # minimum up-time in hours, as a whole number for range()
        P = int(model.Periods())                    # number of hours in one year
        terms = []                                  # empty list, will hold the start-up variables to sum
        for k in range(mut):                        # k = hours to look back from t: 0, 1, ..., mut-1
            tau, yy = t - k, yt                     # tau = t - k is the hour looked at, yy starts as the year of t
            while tau < 1:                          # tau below 1 is no hour of this year, it lies in the previous year:
                tau += P                            #   convert it to the matching hour at the end of that year
                yy -= 1                             #   and move one year back
            if yy < 1:                              # year 0 does not exist: no earlier starts, stop looking back
                break                               #   leaves the for loop, the remaining k are skipped
            terms.append(model.Fuel_Cell_Startup_Units[s, yy, fc, tau])  # add the start-ups of (yy, tau) to the list
        return model.Fuel_Cell_Online_Units[s, yt, fc, t] >= sum(terms)  # online modules >= sum of the list. So they are not allowed to shutdown because then this value will be breached.

    # Fuel cell: MILP unit commitment: a stopped module stays offline Fuel_Cell_Min_Down_Time hours (switched off in Model_Resolution)
    def Fuel_Cell_Min_Down_Time(model, s, yt, ut, fc, t):
        """Minimum down-time of a shut-down SOFC module, part of unit commitment (MILP only). It uses
        the shutdowns counted by Fuel_Cell_Shutdown_Definition.

            Units[ut] - Online[t] >= Shutdown[t] + Shutdown[t-1] + ... + Shutdown[t-(MDT-1)]

        In every hour t, the module shutdowns of the last MDT hours (hour t included) are counted.
        The number of offline modules (installed minus online) cannot drop below this count, so a
        shut-down module cannot start again during its MDT hours. After that, its shutdown leaves
        the count and it can start. Modules are counted, not tracked individually.

        Hour 1 of a year looks back into the last hours of the previous year. Before hour 1 of
        year 1 there are no shutdowns to count, so the count is shorter there.
        """
        mdt = int(model.Fuel_Cell_Min_Down_Time[fc])  # minimum down-time in hours, as a whole number for range()
        P = int(model.Periods())                      # number of hours in one year
        terms = []                                    # empty list, will hold the shutdown variables to sum
        for k in range(mdt):                          # k = hours to look back from t: 0, 1, ..., mdt-1
            tau, yy = t - k, yt                       # tau = t - k is the hour looked at, yy starts as the year of t
            while tau < 1:                            # tau below 1 is no hour of this year, it lies in the previous year:
                tau += P                              #   convert it to the matching hour at the end of that year
                yy -= 1                               #   and move one year back
            if yy < 1:                                # year 0 does not exist: no earlier shutdowns, stop looking back
                break                                 #   leaves the for loop, the remaining k are skipped
            terms.append(model.Fuel_Cell_Shutdown_Units[s, yy, fc, tau])  # add the shutdowns of (yy, tau) to the list
        return model.Fuel_Cell_Units[ut, fc] - model.Fuel_Cell_Online_Units[s, yt, fc, t] >= sum(terms)  # offline modules >= sum of the list. So they are not allowed to startup because then this value will be breached.

    # Fuel cell: ramp-up limit: running modules rise at most Ramp_Rate per hour, a starting module may jump to its minimum load
    def Fuel_Cell_Ramp_Up(model, s, yt, ut, fc, t):
        """SOFC ramp-up limit. Should always be active: Fuel_Cell_Ramp_Constraint = 0 exists
        only for validation of the model.

            E[t] - E[t-1] <= (Ramp_Rate * running + Min_output * starting) * Nominal_Capacity * Delta_Time

        E is the SOFC energy per time step [Wh]; with hourly time steps Fuel_Cell_Ramp_Rate is a fraction of the capacity per hour.

        Modules that are online (running = Online[t] - Startup[t]), may raise its output by at most
        Ramp_Rate x its capacity per hour.

        Starting modules (starting = Startup[t]): can only jump from 0 to its minimum load (Min_output),
        the Ramp_Rate does not apply when a module is starting up and only can move within this timestep to the minimum load.
        This is done in order to separate the effects of starting up from the effects of ramping, which allows a lower ramp rate than minimum load.
        """
        P = int(model.Periods())                                                             # number of hours in one year
        # Output in the previous hour (prev):
        if t == 1 and yt == 1:                                                               # first hour of the project:
            prev = 0                                                                         #   the SOFC starts from zero
        elif t == 1:                                                                         # first hour of a later year:
            prev = model.Fuel_Cell_Energy_Production[s, yt - 1, fc, P]                       #   last hour of the previous year
        else:                                                                                # any other hour:
            prev = model.Fuel_Cell_Energy_Production[s, yt, fc, t - 1]                       #   previous hour of this year
        # Ramp limit:
        if model.Fuel_Cell_Unit_Commitment == 0:                                             # without unit commitment (check):
            return (model.Fuel_Cell_Energy_Production[s, yt, fc, t] - prev                   # rise in output from the previous hour [Wh]
                    <= model.Fuel_Cell_Ramp_Rate[fc]                                         #   <= ramp rate
                    * model.Fuel_Cell_Units[ut, fc] * model.Fuel_Cell_Nominal_Capacity_milp[fc] * model.Delta_Time) #   x installed capacity x time step [Wh]
        starting = model.Fuel_Cell_Startup_Units[s, yt, fc, t]                               # modules that start in hour t
        running = model.Fuel_Cell_Online_Units[s, yt, fc, t] - starting                      # modules that were already online and stay online
        return (model.Fuel_Cell_Energy_Production[s, yt, fc, t] - prev                       # rise in output from the previous hour [Wh]
                <= (model.Fuel_Cell_Ramp_Rate[fc] * running                                  #   <= ramp rate for each running module
                    + model.Fuel_Cell_Min_output[fc] * starting)                             #   + minimum load for each starting module
                * model.Fuel_Cell_Nominal_Capacity_milp[fc] * model.Delta_Time)              #   x module capacity x time step [Wh]

    # Fuel cell: ramp-down limit: running modules fall at most Ramp_Rate per hour, a stopping module leaves from its minimum load
    def Fuel_Cell_Ramp_Down(model, s, yt, ut, fc, t):
        """SOFC ramp-down limit. Should always be active: Fuel_Cell_Ramp_Constraint = 0 exists
        only for validation of the model.

            E[t-1] - E[t] <= (Ramp_Rate * running + Min_output * stopping) * Nominal_Capacity * Delta_Time

        E is the SOFC energy per time step [Wh]; with hourly time steps Fuel_Cell_Ramp_Rate is a fraction of the capacity per hour.

        Modules that stay online (running = Online[t] - Startup[t]) may lower their output by at most
        Ramp_Rate x their capacity per hour.

        Stopping modules (stopping = Online[t-1] - Online[t] + Startup[t], so no shutdown variable is needed):
        can only drop from their minimum load (Min_output) to 0, the Ramp_Rate does not apply when a module is
        shutting down. A module above its minimum load therefore has to ramp down first.
        This is done in order to separate the effects of shutting down from the effects of ramping, which allows a lower ramp rate than minimum load.
        """
        P = int(model.Periods())                                                             # number of hours in one year
        # Output in the previous hour (prev):
        if t == 1 and yt == 1:                                                               # first hour of the project:
            return Constraint.Skip                                                           #   no previous hour, so no constraint
        elif t == 1:                                                                         # first hour of a later year:
            prev = model.Fuel_Cell_Energy_Production[s, yt - 1, fc, P]                       #   last hour of the previous year
        else:                                                                                # any other hour:
            prev = model.Fuel_Cell_Energy_Production[s, yt, fc, t - 1]                       #   previous hour of this year
        # Ramp limit:
        if model.Fuel_Cell_Unit_Commitment == 0:                                             # without unit commitment (check):
            return (prev - model.Fuel_Cell_Energy_Production[s, yt, fc, t]                   # fall in output from the previous hour [Wh]
                    <= model.Fuel_Cell_Ramp_Rate[fc]                                         #   <= ramp rate
                    * model.Fuel_Cell_Units[ut, fc] * model.Fuel_Cell_Nominal_Capacity_milp[fc] * model.Delta_Time) #   x installed capacity x time step [Wh]
        starting = model.Fuel_Cell_Startup_Units[s, yt, fc, t]                               # modules that start in hour t
        running = model.Fuel_Cell_Online_Units[s, yt, fc, t] - starting                      # modules that stay online
        online_prev = (model.Fuel_Cell_Online_Units[s, yt - 1, fc, P] if t == 1              # online modules in the previous hour: last hour of the previous year
                       else model.Fuel_Cell_Online_Units[s, yt, fc, t - 1])                  #   or previous hour of this year
        stopping = online_prev - model.Fuel_Cell_Online_Units[s, yt, fc, t] + starting       # modules that shut down in hour t
        return (prev - model.Fuel_Cell_Energy_Production[s, yt, fc, t]                       # fall in output from the previous hour [Wh]
                <= (model.Fuel_Cell_Ramp_Rate[fc] * running                                  #   <= ramp rate for each running module
                    + model.Fuel_Cell_Min_output[fc] * stopping)                             #   + minimum load for each stopping module
                * model.Fuel_Cell_Nominal_Capacity_milp[fc] * model.Delta_Time)              #   x module capacity x time step [Wh]

    # Islanding back-up (new): during a grid outage a grid-forming source (genset, battery; off-grid also the fuel cell) covers a share of demand
    def Islanding_Generator_Backup(model, s, yt, ut, t):
        """Islanding back-up: during a grid outage, grid-forming components must supply at least a
        minimum share of the demand (only built when Islanding_Backup_Constraint == 1).

            grid_forming_supply[t] >= Islanding_Backup_Share * Demand[t]

        Hours in which there is no outage (Grid_Availability = 1) are skipped. Which components
        count as grid_forming_supply depends on Model_Components: genset output and battery discharge (0),
        battery discharge only (1) or genset output only (2).

        PV and wind are grid-following and never count: they can only supply the rest of the demand,
        next to a grid-forming source. The SOFC depends on the grid connection:
        - With a grid connection (Grid_Connection = 1) it is assumed to have a grid-following inverter that follows the grid-forming components, which have to fulfil the islanding backup share.
        - Off-grid (Grid_Connection = 0) Grid_Availability is 0 in every hour, so the islanding backup share applies in
          every hour. There the SOFC is assumed to have a grid-forming inverter and counts as grid-forming supply.
        """
        if model.Grid_Availability[s, yt, t] != 0:                                         # grid available in this hour: no islanding,
            return Constraint.Skip                                                         # no constraint applied for this hour
        Min_Islanding_Energy = model.Islanding_Backup_Share * model.Energy_Demand[s, yt, t] # energy the grid-forming sources must supply at least in this hour [Wh]
        grid_forming_sofc_supply = 0                                                       # SOFC counts only off-grid (with a grid connection it follows the grid)
        if model.Grid_Connection == 0 and model.Fuel_Cell_Connection == 1:                 # off-grid with an SOFC; without an SOFC its output variable is free, so it must not count
            grid_forming_sofc_supply = sum(model.Fuel_Cell_Energy_Production[s, yt, fc, t] for fc in model.fuel_cell_types) #   total SOFC output in this hour [Wh]
        if model.Model_Components == 1:                                                    # batteries only (no genset):
            return model.Battery_Outflow[s, yt, t] + grid_forming_sofc_supply >= Min_Islanding_Energy #   battery discharge + SOFC must cover the share
        grid_forming_gen_supply = sum(model.Generator_Energy_Total[s, yt, g, t] for g in model.generator_types) # total genset output in this hour [Wh]
        if model.Model_Components == 0:                                                    # batteries and gensets:
            return grid_forming_gen_supply + model.Battery_Outflow[s, yt, t] + grid_forming_sofc_supply >= Min_Islanding_Energy #   genset + battery discharge + SOFC must cover the share
        return grid_forming_gen_supply + grid_forming_sofc_supply >= Min_Islanding_Energy  # gensets only (Model_Components = 2): genset + SOFC must cover the share

    "Lost load constraints"
    def Maximum_Lost_Load(model,s,yt): # Maximum admittable lost load
        return model.Lost_Load_Fraction >= (sum(model.Lost_Load[s,yt,t] for t in model.periods)/sum(model.Energy_Demand[s,yt,t] for t in model.periods))
    
    "Emission constraints"
    def RES_emission(model): #LCA emissions of RES
        upgrade_years_list = [1 for i in range(len(model.steps))]
        s_dur = model.Step_Duration 
        for i in range(1, len(model.steps)): 
            upgrade_years_list[i] = upgrade_years_list[i-1] + s_dur  
        yu_tuples_list = [[] for i in model.years]  
        for y in model.years:      
            for i in range(len(upgrade_years_list)-1):
                if y >= upgrade_years_list[i] and y < upgrade_years_list[i+1]:
                    yu_tuples_list[y-1] = (y, model.steps[i+1])          
                elif y >= upgrade_years_list[-1]:
                    yu_tuples_list[y-1] = (y, len(model.steps))            
        tup_list = [[] for i in range(len(model.steps)-1)]  
        for i in range(0, len(model.steps) - 1):
            tup_list[i] = yu_tuples_list[model.Step_Duration*i + model.Step_Duration]
            
        return model.RES_emission == sum(model.RES_unit_CO2_emission[r]*((model.RES_Units_milp[1,r]*model.RES_Nominal_Capacity[r]) - model.RES_capacity[r])/1e3 for r in model.renewable_sources)+sum(sum(model.RES_unit_CO2_emission[r]*(model.RES_Units_milp[ut,r]-model.RES_Units_milp[ut-1,r])*model.RES_Nominal_Capacity[r]/1e3 for (yt,ut) in tup_list) for r in model.renewable_sources)
    
    def GEN_emission(model): #LCA emissions of generator
        upgrade_years_list = [1 for i in range(len(model.steps))]
        s_dur = model.Step_Duration 
        for i in range(1, len(model.steps)): 
            upgrade_years_list[i] = upgrade_years_list[i-1] + s_dur  
        yu_tuples_list = [[] for i in model.years]  
        for y in model.years:      
            for i in range(len(upgrade_years_list)-1):
                if y >= upgrade_years_list[i] and y < upgrade_years_list[i+1]:
                    yu_tuples_list[y-1] = (y, model.steps[i+1])          
                elif y >= upgrade_years_list[-1]:
                    yu_tuples_list[y-1] = (y, len(model.steps))            
        tup_list = [[] for i in range(len(model.steps)-1)]  
        for i in range(0, len(model.steps) - 1):
            tup_list[i] = yu_tuples_list[model.Step_Duration*i + model.Step_Duration]
            
        return model.GEN_emission == sum(((model.Generator_Units[1,g]*model.Generator_Nominal_Capacity_milp[g])-model.Generator_capacity[g])/1e3*model.GEN_unit_CO2_emission[g] for g in model.generator_types)+sum(sum(((model.Generator_Units[ut,g]-model.Generator_Units[ut-1,g])*model.Generator_Nominal_Capacity_milp[g])/1e3*model.GEN_unit_CO2_emission[g] for (yt,ut) in tup_list) for g in model.generator_types)
    
    def FUEL_emission(model,s,yt,ut,g,t): #Emissions from fuel consumption
        return model.FUEL_emission[s,yt,g,t] == model.Generator_Energy_Total[s,yt,g,t]/model.Fuel_LHV[g]/model.Generator_Efficiency[g]*model.FUEL_unit_CO2_emission[g] 
    
    def GRID_emission(model, s, y, t):
        if y >= model.Year_Grid_Connection:
            return model.GRID_emission[s,y,t] == model.Energy_From_Grid[s,y,t] * model.National_Grid_Specific_CO2_emissions/1e3
        else:
            return model.GRID_emission[s, y, t] == 0    

    
    def BESS_emission(model): #LCA emissions of generator
        upgrade_years_list = [1 for i in range(len(model.steps))]
        s_dur = model.Step_Duration 
        for i in range(1, len(model.steps)): 
            upgrade_years_list[i] = upgrade_years_list[i-1] + s_dur  
        yu_tuples_list = [[] for i in model.years]  
        for y in model.years:      
            for i in range(len(upgrade_years_list)-1):
                if y >= upgrade_years_list[i] and y < upgrade_years_list[i+1]:
                    yu_tuples_list[y-1] = (y, model.steps[i+1])          
                elif y >= upgrade_years_list[-1]:
                    yu_tuples_list[y-1] = (y, len(model.steps))            
        tup_list = [[] for i in range(len(model.steps)-1)]  
        for i in range(0, len(model.steps) - 1):
            tup_list[i] = yu_tuples_list[model.Step_Duration*i + model.Step_Duration]
            
        return model.BESS_emission == ((model.Battery_Units[1]*model.Battery_Nominal_Capacity_milp)-model.Battery_capacity)/1e3*model.BESS_unit_CO2_emission+sum(((model.Battery_Units[ut]-model.Battery_Units[ut-1])*model.Battery_Nominal_Capacity_milp)/1e3*model.BESS_unit_CO2_emission for (yt,ut) in tup_list)
        
    def Scenario_FUEL_emission(model,s): 
        return model.Scenario_FUEL_emission[s] == sum(sum(sum(model.Generator_Energy_Total[s,y,g,t]/model.Fuel_LHV[g]/model.Generator_Efficiency[g]*model.FUEL_unit_CO2_emission[g]  for t in model.periods) for y in model.years) for g in model.generator_types) 
    
    def Scenario_GRID_emission(model, s):
        Total_Grid_Emission = 0
        for y in range(1, model.Years + 1):
            if y >= model.Year_Grid_Connection:
                Total_Grid_Emission += sum(model.Energy_From_Grid[s, y, t] * model.National_Grid_Specific_CO2_emissions / 1e3 for t in model.periods)
        return model.Scenario_GRID_emission[s] == Total_Grid_Emission
    
    "Grid constraints"  
    def Maximum_Power_From_Grid(model,s,y,t):
        if y < model.Year_Grid_Connection or model.Grid_Availability[s, y, t] == 0:
            return model.Energy_From_Grid[s,y,t] == 0
        else:
            return model.Energy_From_Grid[s,y,t] <= model.Maximum_Grid_Power*1000*model.Delta_Time
    
    def Maximum_Power_To_Grid(model,s,y,t):
        if y < model.Year_Grid_Connection or model.Grid_Connection_Type == 1 or model.Grid_Availability[s, y, t] == 0:
            return model.Energy_To_Grid[s, y, t] == 0
        elif model.Grid_Connection_Type == 0:
            return model.Energy_To_Grid[s, y, t] <= model.Maximum_Grid_Power*1000*model.Delta_Time
        
    def Single_Flow_Energy_To_Grid(model,s,yt,ut,t):
        return model.Energy_To_Grid[s,yt,t] <= model.Single_Flow_Grid[s,yt,t]*model.Large_Constant
        
    def Single_Flow_Energy_From_Grid(model,s,yt,ut,t):
        return model.Energy_From_Grid[s,yt,t] <= (1-model.Single_Flow_Grid[s,yt,t])*model.Large_Constant   



