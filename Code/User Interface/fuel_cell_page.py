import tkinter as tk
from tkinter import font as tkFont
from tkinter import messagebox, ttk


class TopSectionFrame(tk.Frame):
    def __init__(self, parent, university_name, *args, **kwargs):
        super().__init__(parent, *args, **kwargs)
        self.configure(background='#0f2c53')
        self.parent = parent

        self.name_label = tk.Label(
            self,
            text=university_name,
            font=("Arial", 10, "italic"),
            fg="white",
            background='#0f2c53',
        )
        self.name_label.grid(row=0, column=2, pady=15, sticky='e')
        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(2, weight=1)


class NavigationFrame(tk.Frame):
    def __init__(self, parent, back_command, next_command, *args, **kwargs):
        super().__init__(parent, *args, **kwargs)
        self.configure(
            background='#0f2c53',
            highlightbackground='#0f2c53',
            highlightthickness=2,
        )

        self.back_button = ttk.Button(self, text="Back", command=back_command)
        self.back_button.grid(row=0, column=0, sticky='w', padx=10, pady=10)
        self.next_button = ttk.Button(self, text="Next", command=next_command)
        self.next_button.grid(row=0, column=2, sticky='e', padx=10, pady=10)
        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=0)
        self.grid_columnconfigure(2, weight=1)


class ToolTip:
    def __init__(self, widget, text):
        self.widget = widget
        self.text = text
        self.tipwindow = None

    def show_tip(self):
        if self.tipwindow or not self.text:
            return
        x = self.widget.winfo_rootx() + 25
        y = self.widget.winfo_rooty() + 20
        self.tipwindow = tk.Toplevel(self.widget)
        self.tipwindow.wm_overrideredirect(True)
        self.tipwindow.wm_geometry(f"+{x}+{y}")
        tk.Label(
            self.tipwindow,
            text=self.text,
            justify=tk.LEFT,
            background="#ffffff",
            relief=tk.SOLID,
            borderwidth=1,
            font=("tahoma", "8", "normal"),
            wraplength=450,
        ).pack(ipadx=1)

    def hide_tip(self):
        if self.tipwindow:
            self.tipwindow.destroy()
            self.tipwindow = None


def create_tooltip(widget, text):
    tooltip = ToolTip(widget, text)
    widget.bind('<Enter>', lambda _event: tooltip.show_tip())
    widget.bind('<Leave>', lambda _event: tooltip.hide_tip())


class FuelCellPage(tk.Frame):
    def __init__(self, parent, controller):
        ttk.Frame.__init__(self, parent)
        self.controller = controller
        self.grid_rowconfigure(0, weight=0)
        self.grid_rowconfigure(1, weight=1)
        self.grid_rowconfigure(2, weight=0)
        self.grid_columnconfigure(0, weight=1)

        self.top_section = TopSectionFrame(self, "MicroGridsPy")
        self.top_section.grid(row=0, column=0, sticky='ew')
        self._setup_scrollable_area()

        self.nav_frame = NavigationFrame(
            self,
            back_command=controller.show_previous_page_from_fuel_cell,
            next_command=self.on_confirm_and_next,
        )
        self.nav_frame.grid(row=2, column=0, sticky='ew')

        self.title_font = tkFont.Font(family="Helvetica", size=14, weight="bold")
        self.subtitle_font = tkFont.Font(family="Helvetica", size=12, underline=True)
        self.italic_font = tkFont.Font(family="Helvetica", size=10, slant="italic")

        # Order on the page; parameters greyed out with the current settings are moved to the bottom
        self.parameter_defaults = {
            "Fuel_Cell_Names": "SOFC",
            "Fuel_Cell_Efficiency": 0.536,
            "Fuel_Cell_Specific_Investment_Cost": 8.38,
            "Fuel_Cell_Specific_OM_Cost": 0.0157,
            "Fuel_Cell_Lifetime": 20,
            "Fuel_Cell_Stack_Replacement_Fraction": 0.203,
            "Fuel_Cell_Stack_Lifetime": 8,
            "Fuel_Cell_Fuel_Names": "Biogas",
            "Fuel_Cell_Fuel_LHV": 6250.0,
            "Fuel_Cell_Fuel_Specific_Start_Cost": 0.0596,
            "Fuel_Cell_Fuel_Specific_Cost_Rate": 0.0,
            "Fuel_Cell_Nominal_Capacity_milp": 20000.0,
            "Fuel_Cell_Min_output": 0.3,
            "Fuel_Cell_Start_Cost": 14.2,
            "Fuel_Cell_Startup_Fuel": 3.9,
            "Fuel_Cell_Ramp_Rate": 0.69,
            "Fuel_Cell_FUEL_unit_CO2_emission": 0.0,
            "Fuel_Cell_capacity": 0.0,
            "Fuel_Cell_years": 0,
            "Fuel_Cell_Min_Up_Time": 24,
            "Fuel_Cell_Min_Down_Time": 24,
        }
        # Fuel_Cell_Initial_Online is an internal boundary term (modules hot before hour 1);
        # kept in the model / .dat with default 0, not exposed in the UI.
        self.text_parameters = {"Fuel_Cell_Names", "Fuel_Cell_Fuel_Names"}
        self.integer_parameters = {"Fuel_Cell_Lifetime", "Fuel_Cell_Stack_Lifetime", "Fuel_Cell_years", "Fuel_Cell_Min_Up_Time", "Fuel_Cell_Min_Down_Time"}
        self.fraction_parameters = {
            "Fuel_Cell_Efficiency",
            "Fuel_Cell_Specific_OM_Cost",
            "Fuel_Cell_Stack_Replacement_Fraction",
            "Fuel_Cell_Min_output",
            "Fuel_Cell_Ramp_Rate",
        }
        self.positive_parameters = {
            "Fuel_Cell_Efficiency",
            "Fuel_Cell_Lifetime",
            "Fuel_Cell_Stack_Lifetime",
            "Fuel_Cell_Fuel_LHV",
            "Fuel_Cell_Nominal_Capacity_milp",
            "Fuel_Cell_Start_Cost",
            "Fuel_Cell_Startup_Fuel",
            "Fuel_Cell_Ramp_Rate",
        }
        self.signed_parameters = {"Fuel_Cell_Fuel_Specific_Cost_Rate"}
        self.milp_parameters = {
            "Fuel_Cell_Nominal_Capacity_milp",
            "Fuel_Cell_Min_output",
            "Fuel_Cell_Start_Cost",
            "Fuel_Cell_Startup_Fuel",
            "Fuel_Cell_Min_Up_Time",
            "Fuel_Cell_Min_Down_Time",
        }
        self.brownfield_parameters = {"Fuel_Cell_capacity", "Fuel_Cell_years"}
        self.co2_parameters = {"Fuel_Cell_FUEL_unit_CO2_emission"}  # only with multi-objective optimization (CO2)
        self.switched_off_parameters = {"Fuel_Cell_Min_Up_Time", "Fuel_Cell_Min_Down_Time"}  # constraints commented out in Model_Resolution.py, so always greyed out
        self.current_milp = bool(controller.get_milp_formulation_value())
        self.current_brownfield = controller.get_brownfield_value() == 0
        self.current_multiobjective = False
        self.parameter_widgets = {param: [] for param in self.parameter_defaults}

        ttk.Label(
            self.inner_frame,
            text="Fuel Cell Parameters",
            font=self.title_font,
        ).grid(row=1, column=0, columnspan=4, pady=10, sticky='w')
        ttk.Label(
            self.inner_frame,
            text=(
                "Define the fuel-cell technologies available to the optimization. "
                "The fuel cell is enabled or disabled on the start page."
            ),
            font=self.italic_font,
            wraplength=850,
            justify='left',
        ).grid(row=2, column=0, columnspan=5, pady=(0, 10), sticky='w')

        ttk.Label(self.inner_frame, text="Fuel_Cell_Types").grid(
            row=3, column=0, pady=(0, 15), sticky='w'
        )
        self.Fuel_Cell_Types_var = tk.IntVar(value=1)
        count_vcmd = (self.register(self.validate_nonnegative_integer), '%P')
        self.Fuel_Cell_Types_entry = ttk.Entry(
            self.inner_frame,
            textvariable=self.Fuel_Cell_Types_var,
            validate='key',
            validatecommand=count_vcmd,
        )
        self.Fuel_Cell_Types_entry.grid(row=3, column=1, pady=(0, 15), sticky='w')
        ttk.Button(
            self.inner_frame,
            text="Update Parameters Configuration",
            command=self.update_fuel_cell_configuration,
        ).grid(row=3, column=2, columnspan=2, pady=(0, 15), sticky='w')

        self.unused_note = ttk.Label(
            self.inner_frame,
            text="Note: greyed-out parameters are not used with the current settings.",
            font=self.italic_font,
            wraplength=850,
            justify='left',
        )
        self.unused_note.grid(row=22, column=0, columnspan=5, pady=10, sticky='w')

        self.tooltips = {
            "Fuel_Cell_Names": "Name of the fuel cell technology.",
            "Fuel_Cell_Efficiency": "Electrical efficiency [-].",
            "Fuel_Cell_Specific_Investment_Cost": "Specific investment cost [USD/W].",
            "Fuel_Cell_Specific_OM_Cost": "Yearly O&M cost as a fraction of the investment cost [-].",
            "Fuel_Cell_Lifetime": "Lifetime of the fuel cell without its stack [years].",
            "Fuel_Cell_Stack_Replacement_Fraction": "Cost of a new stack as a fraction of the investment cost [-].",
            "Fuel_Cell_Stack_Lifetime": "Years between stack replacements [years].",
            "Fuel_Cell_Fuel_Names": "Name of the fuel.",
            "Fuel_Cell_Fuel_LHV": "Lower heating value of the fuel [Wh/m3].",
            "Fuel_Cell_FUEL_unit_CO2_emission": "CO2 emission of the fuel [kgCO2/m3]; used with multi-objective optimization.",
            "Fuel_Cell_Nominal_Capacity_milp": "Capacity of one fuel cell module [W] (MILP).",
            "Fuel_Cell_Min_output": "Minimum output of a running module, as a fraction of its capacity [-] (MILP).",
            "Fuel_Cell_capacity": "Existing fuel cell capacity [W] (brownfield).",
            "Fuel_Cell_years": "Age of the existing fuel cell [years] (brownfield).",
            "Fuel_Cell_Fuel_Specific_Start_Cost": "Fuel price in the first project year [USD/m3].",
            "Fuel_Cell_Fuel_Specific_Cost_Rate": "Yearly change of the fuel price [-]; negative values allowed.",
            "Fuel_Cell_Start_Cost": "Cost per module start [USD/start]: electricity consumed during start-up, converted to USD (MILP).",
            "Fuel_Cell_Startup_Fuel": "Fuel burned to heat up a module per start, in hours of full-load fuel use [h] (MILP).",
            "Fuel_Cell_Min_Up_Time": "Minimum hours a started module stays on [h].",
            "Fuel_Cell_Min_Down_Time": "Minimum hours a stopped module stays off [h].",
            "Fuel_Cell_Ramp_Rate": "Maximum change in output per hour, as a fraction of the capacity [-].",
        }

        self.update_fuel_cell_configuration()

    def _setup_scrollable_area(self):
        self.main_frame = ttk.Frame(self)
        self.main_frame.grid(row=1, column=0, sticky='nsew', padx=10, pady=10)
        self.main_frame.grid_rowconfigure(0, weight=1)
        self.main_frame.grid_columnconfigure(0, weight=1)

        self.canvas = tk.Canvas(self.main_frame)
        self.canvas.grid(row=0, column=0, sticky='nsew')
        self.v_scrollbar = ttk.Scrollbar(
            self.main_frame, orient='vertical', command=self.canvas.yview
        )
        self.v_scrollbar.grid(row=0, column=1, sticky='ns')
        self.h_scrollbar = ttk.Scrollbar(
            self.main_frame, orient='horizontal', command=self.canvas.xview
        )
        self.h_scrollbar.grid(row=1, column=0, sticky='ew')
        self.canvas.configure(
            yscrollcommand=self.v_scrollbar.set,
            xscrollcommand=self.h_scrollbar.set,
        )

        self.inner_frame = ttk.Frame(self.canvas)
        self.canvas_window = self.canvas.create_window(
            (0, 0), window=self.inner_frame, anchor='nw'
        )
        self.canvas.bind('<Configure>', self._on_canvas_configure)
        self.inner_frame.bind(
            '<Configure>',
            lambda _event: self.canvas.configure(scrollregion=self.canvas.bbox('all')),
        )

    def _on_canvas_configure(self, event):
        requested_width = self.inner_frame.winfo_reqwidth()
        self.canvas.itemconfig(self.canvas_window, width=max(event.width, requested_width))

    def validate_nonnegative_integer(self, proposed):
        return proposed == "" or proposed.isdigit()

    def validate_number(self, proposed, allow_negative=False):
        if proposed in {"", "-"}:
            return True
        try:
            value = float(proposed)
        except ValueError:
            self.bell()
            return False
        valid = allow_negative or value >= 0
        if not valid:
            self.bell()
        return valid

    def validate_fraction(self, proposed):
        if proposed == "":
            return True
        try:
            value = float(proposed)
        except ValueError:
            self.bell()
            return False
        valid = 0 <= value <= 1
        if not valid:
            self.bell()
        return valid

    def _validation_command(self, param):
        if param in self.text_parameters:
            return None
        if param in self.integer_parameters:
            return (self.register(self.validate_nonnegative_integer), '%P')
        if param in self.fraction_parameters:
            return (self.register(self.validate_fraction), '%P')
        allow_negative = param in self.signed_parameters
        return (
            self.register(lambda value, signed=allow_negative: self.validate_number(value, signed)),
            '%P',
        )

    def _parameter_state(self, param):
        if param in self.switched_off_parameters:
            return 'disabled'
        if param in self.milp_parameters and not self.current_milp:
            return 'disabled'
        if param in self.brownfield_parameters and not self.current_brownfield:
            return 'disabled'
        if param in self.co2_parameters and not self.current_multiobjective:
            return 'disabled'
        return 'normal'

    def configure_parameter_states(self, milp_formulation, greenfield_investment, multiobjective_optimization):
        self.current_milp = bool(milp_formulation)
        self.current_brownfield = greenfield_investment == 0
        self.current_multiobjective = bool(multiobjective_optimization)
        self.update_fuel_cell_configuration()      # rebuild, so the greyed-out parameters move to the bottom

    def update_fuel_cell_configuration(self):
        preserved = {
            param: [var.get() for var, _label, _entry in widgets]
            for param, widgets in self.parameter_widgets.items()
        }
        for widgets in self.parameter_widgets.values():
            for _var, label, entry in widgets:
                if label:
                    label.destroy()
                entry.destroy()
        self.parameter_widgets = {param: [] for param in self.parameter_defaults}

        try:
            fuel_cell_types = int(self.Fuel_Cell_Types_entry.get())
        except (TypeError, ValueError):
            fuel_cell_types = 0

        row_start = 5
        ordered = sorted(self.parameter_defaults.items(),
                         key=lambda item: self._parameter_state(item[0]) == 'disabled')   # greyed-out parameters at the bottom
        for row_offset, (param, default) in enumerate(ordered):
            row = row_start + row_offset
            for index in range(fuel_cell_types):
                value = preserved.get(param, [])[index] if index < len(preserved.get(param, [])) else default
                if param in self.text_parameters:
                    variable = tk.StringVar(value=value)
                elif param in self.integer_parameters:
                    variable = tk.IntVar(value=value)
                else:
                    variable = tk.DoubleVar(value=value)
                label = None
                if index == 0:
                    label = ttk.Label(self.inner_frame, text=param)
                    label.grid(row=row, column=0, sticky='w')

                entry = ttk.Entry(
                    self.inner_frame,
                    textvariable=variable,
                    validate='key',
                    validatecommand=self._validation_command(param),
                    state=self._parameter_state(param),
                )
                entry.grid(row=row, column=index + 1, padx=(5, 0), sticky='w')
                if label:
                    label.config(state=self._parameter_state(param))
                create_tooltip(entry, self.tooltips.get(param, ""))
                self.parameter_widgets[param].append((variable, label, entry))

        self.unused_note.grid(row=row_start + len(self.parameter_defaults), column=0, columnspan=5, pady=10, sticky='w')
        self.canvas.configure(scrollregion=self.canvas.bbox('all'))

    def _show_input_warning(self, title, message, entry=None, show_warning=True):
        if show_warning:
            messagebox.showwarning(title, message)
        if entry is not None:
            entry.focus_set()

    def _collect_input_data(self, show_warning=True):
        """Validate raw entry text and return values ready for Parameters.dat."""
        fuel_cell_types_text = self.Fuel_Cell_Types_entry.get().strip()
        try:
            fuel_cell_types = int(fuel_cell_types_text)
        except ValueError:
            self._show_input_warning(
                "Invalid number of fuel-cell types",
                "Fuel_Cell_Types must be a non-negative integer.",
                self.Fuel_Cell_Types_entry,
                show_warning,
            )
            return None

        if fuel_cell_types < 0:
            self._show_input_warning(
                "Invalid number of fuel-cell types",
                "Fuel_Cell_Types must be a non-negative integer.",
                self.Fuel_Cell_Types_entry,
                show_warning,
            )
            return None

        if any(len(widgets) != fuel_cell_types for widgets in self.parameter_widgets.values()):
            self._show_input_warning(
                "Fuel-cell configuration not updated",
                "Press 'Update configuration' after changing Fuel_Cell_Types before continuing.",
                self.Fuel_Cell_Types_entry,
                show_warning,
            )
            return None

        data = {'Fuel_Cell_Types': fuel_cell_types}
        for param, widgets in self.parameter_widgets.items():
            values = []
            for index, (_variable, _label, entry) in enumerate(widgets, start=1):
                raw_value = entry.get().strip()
                if not raw_value:
                    self._show_input_warning(
                        "Missing value",
                        f"Please enter {param} for fuel-cell type {index}.",
                        entry,
                        show_warning,
                    )
                    return None

                if param in self.text_parameters:
                    value = raw_value
                else:
                    try:
                        value = int(raw_value) if param in self.integer_parameters else float(raw_value)
                    except ValueError:
                        expected = "an integer" if param in self.integer_parameters else "a number"
                        self._show_input_warning(
                            "Invalid value",
                            f"{param} must be {expected} for fuel-cell type {index}.",
                            entry,
                            show_warning,
                        )
                        return None

                    if param in self.fraction_parameters and not 0 <= value <= 1:
                        self._show_input_warning(
                            "Invalid fraction",
                            f"{param} must be between zero and one for fuel-cell type {index}.",
                            entry,
                            show_warning,
                        )
                        return None
                    if param not in self.signed_parameters and value < 0:
                        self._show_input_warning(
                            "Invalid value",
                            f"{param} cannot be negative for fuel-cell type {index}.",
                            entry,
                            show_warning,
                        )
                        return None
                    if param in self.positive_parameters and value <= 0:
                        self._show_input_warning(
                            "Invalid value",
                            f"{param} must be greater than zero for fuel-cell type {index}.",
                            entry,
                            show_warning,
                        )
                        return None
                    if param == "Fuel_Cell_Fuel_Specific_Cost_Rate" and value < -1:
                        self._show_input_warning(
                            "Invalid fuel-price rate",
                            "Fuel_Cell_Fuel_Specific_Cost_Rate cannot be smaller than -1.",
                            entry,
                            show_warning,
                        )
                        return None

                values.append(value)
            data[param] = values

        if self.current_brownfield:
            lifetimes = data['Fuel_Cell_Lifetime']
            ages = data['Fuel_Cell_years']
            for index, (age, lifetime) in enumerate(zip(ages, lifetimes), start=1):
                if age >= lifetime:
                    age_entry = self.parameter_widgets['Fuel_Cell_years'][index - 1][2]
                    self._show_input_warning(
                        "Invalid existing installation age",
                        f"Fuel_Cell_years must be smaller than Fuel_Cell_Lifetime for type {index}.",
                        age_entry,
                        show_warning,
                    )
                    return None

        return data

    def get_validated_input_data(self):
        return self._collect_input_data(show_warning=True)

    def get_input_data(self):
        data = self._collect_input_data(show_warning=False)
        if data is None:
            raise ValueError("Fuel-cell input data is invalid or incomplete.")
        return data

    def _inputs_are_valid(self):
        return self._collect_input_data(show_warning=True) is not None

    def on_confirm_and_next(self):
        if not self._inputs_are_valid():
            return
        self.controller.refresh_plot_page()
        self.controller.show_GridPage()
        
