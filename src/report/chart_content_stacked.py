import math
import textwrap
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
import matplotlib.patches as mpatches
import matplotlib.ticker as mticker
import matplotlib.colors
import seaborn as sns

try:
    import arcpy
except ImportError:
    arcpy = None

from . import ChartContent


class StackedBarChart(ChartContent):
    """100% stacked bar chart showing population breakdown by change group."""
    title = "Access Change Bar Chart"
    key = "stacked_bar"

    def render(self, pdf: PdfPages, report) -> None:
        self.plot_summary_info_counts(pdf, report)
                
    def plot_summary_info_counts(self, pdf:PdfPages, report):
        """
            This function creates a report with stacked bar charts that represent the change in access (Increase, No Change, Decrease) to POI categories pre- and post-network.
            The function creates a separate graph for each threshold for each mode.  
            Args:
                pdf (pdfpages): pdf to write the figure to.
            Returns:
                None
        """
        
        if report.metrics_type == report.METRIC_CUMULATIVE:
            df = self.summary_info_counts_cumulative(report)
        elif report.metrics_type == report.METRIC_DUAL:
            df = self.summary_info_counts_dual(report)

        page_width = report.page_width
        page_height = report.page_height


        # Create category label column
        df["category_lbl"] = np.where(df["category"]=="equal_1", "No Change", "Increased")
        df["category_lbl"] = np.where(df["category"]=="below_1", "Decreased", df["category_lbl"])

        if report.metrics_type == report.METRIC_CUMULATIVE:
            # example of value in thresholds is "within_5"
            thresholds = [c for c in df["threshold"].unique() if isinstance(c, str) and c.startswith("within_")]
            # example of value in thresholds_tick_labels is "Within 5"
            thresholds_tick_labels = [f"Within {c.split('_')[-1]}" for c in thresholds]
        elif report.metrics_type == report.METRIC_DUAL:
            thresholds = ["travel_time_sec"]
            thresholds_tick_labels = ["Travel Time (sec)"]
            nth_dict = dict(zip(report.metrics_df["poi_type"], report.metrics_df["nth_destination"]))

        bar_height = 0.33
        
        # Colors
        if report.metrics_type == report.METRIC_CUMULATIVE:
            color_increase = tuple(v/255.0 for v in report.report_settings["colors_for_access_groups_cumulative_rgba"]["Significant Increase in Access"])
            color_no_change = tuple(v/255.0 for v in report.report_settings["colors_for_access_groups_cumulative_rgba"]["No Change in Access"])
            color_decrease = tuple(v/255.0 for v in report.report_settings["colors_for_access_groups_cumulative_rgba"]["Significant Decrease in Access"])
        elif report.metrics_type == report.METRIC_DUAL:
            color_increase = tuple(v/255.0 for v in report.report_settings["colors_for_access_groups_dual_rgba"]["Significant Increase in Travel Time"])
            color_no_change = tuple(v/255.0 for v in report.report_settings["colors_for_access_groups_dual_rgba"]["No Change in Travel Time"])
            color_decrease = tuple(v/255.0 for v in report.report_settings["colors_for_access_groups_dual_rgba"]["Significant Decrease in Travel Time"])
        
        color_increase = matplotlib.colors.to_hex(color_increase)
        color_no_change = matplotlib.colors.to_hex(color_no_change)
        color_decrease = matplotlib.colors.to_hex(color_decrease)

        patch_group1 = mpatches.Patch(color=color_increase, label='Increase')
        patch_group2 = mpatches.Patch(color=color_decrease, label='Decrease')
        patch_group3 = mpatches.Patch(color=color_no_change, label='No Change')

        # Loop through each mode and threshold
        for mode in df["mode"].unique():
            for threshold, titleTxt in zip(thresholds, thresholds_tick_labels):
                axes = self.create_figure_with_panels((page_width, page_height), 1, 1)
                ax = axes["ax1"]
                
                # Storage
                inc_vals, same_vals, dec_vals = [], [], []
                raw_inc, raw_same, raw_dec = [], [], []
                
                # Compute values per POI category
                for poitype in report.poi_types:
                    cdf = df[(df["mode"] == mode) & (df["threshold"] == threshold) & (df["poi_type"]==poitype)]

                    val_inc = float(cdf[cdf["category_lbl"]=="Increased"]["total_weights"].sum())
                    val_same = float(cdf[cdf["category_lbl"]=="No Change"]["total_weights"].sum())
                    val_dec = float(cdf[cdf["category_lbl"]=="Decreased"]["total_weights"].sum())

                    raw_inc.append(val_inc)
                    raw_same.append(val_same)
                    raw_dec.append(val_dec)

                    total = val_inc + val_same + val_dec
                    total = total if total > 0 else 1
                       
                    # Convert to percentages  
                    inc_vals.append(100 * val_inc  / total)
                    same_vals.append(100 * val_same / total)
                    dec_vals.append(100 * val_dec  / total)

                # Plot 100% stacked bars with different colors for cumulative and dual
                y_positions = np.arange(len(report.poi_types))
                ax.barh(y_positions, inc_vals, height = bar_height, color=color_increase)
                ax.barh(y_positions, same_vals, height = bar_height, left=inc_vals, color=color_no_change)
                ax.barh(y_positions, dec_vals, height = bar_height, left=np.array(inc_vals) + np.array(same_vals),color=color_decrease)

                # Add raw population labels
                # If multiple POIs exist, push below the bottom edge of the bar: (half height) + clearance padding
                label_padding = 0.12
                vertical_offset = 0 if len(y_positions) == 1 else (bar_height / 2) + label_padding
                #vertical_offset = 0 if len(y_positions) == 1 else 0.25
                
                for i, y in enumerate(y_positions):
                    left_inc = 0
                    right_dec = inc_vals[i] + same_vals[i] + dec_vals[i]
                    left_offset = 2
                    right_offset = 16
                    
                     # Increase
                    inc_label = f"Increase: {int(round(raw_inc[i])):,}"
                    ax.text(left_inc + left_offset, y - vertical_offset, inc_label, fontsize=7)
                                   
                    # Decrease
                    dec_label = f"Decrease: {int(round(raw_dec[i])):,}"
                    ax.text(right_dec - right_offset, y - vertical_offset, dec_label, fontsize=7)
                    
                # Axes formatting
                ax.set_xlim([0, 100])
                ax.set_xlabel(f"Percent of {report.metrics_weight_label.replace('_', ' ').title()}")
                ax.set_ylabel("POI Category")
                ax.set_yticks(y_positions)
                
                if report.metrics_type == report.METRIC_CUMULATIVE:
                    ax.set_yticklabels([p.replace(" ","\n") for p in report.poi_types], fontsize=8)
                    ax.set_title(f"{report.metrics_weight_label.replace('_', ' ').title()} Access Change Bar Chart\nDestinations {titleTxt} Minutes ({mode})", fontsize=14, pad = 20)
                elif report.metrics_type == report.METRIC_DUAL:
                    ax.set_yticklabels([p.replace(" ","\n") + "\n" + "N=" + str(int(nth_dict[p])) for p in report.poi_types], fontsize=8)
                    ax.set_title(f"{report.metrics_weight_label.replace('_', ' ').title()} Access Change Bar Chart\nTravel Time to Nth Destination ({mode})", fontsize=14, pad = 20)
                
                ax.text(0.5, .97, f"Total {report.metrics_weight_label.replace('_', ' ').title()}: {int(round(total)):,}", transform=ax.transAxes, ha="center", fontsize=7)

                # Legend panel
                axes["axLeg"].legend(handles=[patch_group1, patch_group3, patch_group2], title="Access to POI" if report.metrics_type == report.METRIC_CUMULATIVE else "Travel Time to Destination", ncol=3, loc='upper center')
                axes["axLeg"].set_axis_off()

                # Chart Description
                if report.metrics_type == report.METRIC_CUMULATIVE:
                    body = (
                       f"Share of {report.metrics_weight_label.replace('_', ' ')} impacted by changes in access to POI categories in the scenario network "
                       "compared to the original network. Shown as 100% stacked bars with labels showing total "
                       f"count of {report.metrics_weight_label.replace('_', ' ')} expected to see an increase, decrease, or no change in access to POIs of "
                       "different types."
                    )
                    threshold_readable = f"Within {threshold.split('_')[1]} min."

                    report.render_desc_text(axes["axDesc"], body, self.title, mode_name=report.mode_to_name[mode], threshold=threshold_readable)

                elif report.metrics_type == report.METRIC_DUAL:
                    body = (
                        f"Share of {report.metrics_weight_label.replace('_', ' ')} impacted by changes in access to POI categories in the scenario network "
                        "compared to the original network. Shown as 100% stacked bars with labels showing total "
                        f"count of {report.metrics_weight_label.replace('_', ' ')} expected to see an increase, decrease, or no change in travel time to the "
                        "Nth destination."
                    )

                    report.render_desc_text(axes["axDesc"], body, self.title, mode_name=report.mode_to_name[mode])

                plt.tight_layout(rect=report.BOTTOM_RECT)
                pdf.savefig(bbox_inches='tight', pad_inches=0.05)
                plt.close()


    
    def summary_info_counts_cumulative(self, report):
        """
            Creates a dataframe with ratios used in plot_summary_info_counts method for cumulative df
            Args:
                None
            Returns:
                result
        """      
        pre_cols = [c for c in report.metrics_df_wide.columns if c.endswith('_pre')]
        thresholds = [c[:-4] for c in pre_cols]  # strip '_pre' suffix

        df = report.metrics_df_wide.copy()

        rows = []

        for t in thresholds:
            pre_col = t + '_pre'
            post_col = t + '_post'
            ratio_col = t + '_post_div_pre'
            # Compute ratio columns if missing
            if ratio_col not in df.columns:
                pre_vals = pd.to_numeric(df[pre_col], errors='coerce').fillna(0).astype(float)
                post_vals = pd.to_numeric(df[post_col], errors='coerce').fillna(0).astype(float)
                with np.errstate(divide='ignore', invalid='ignore'):
                    ratio = post_vals / pre_vals
                    ratio = np.where(
                        pre_vals == 0,
                        np.where(post_vals == 0, 1.0, np.inf),
                        ratio
                    )
                df[ratio_col] = ratio

            # Apply category per ratio column, avoid modifying entire df multiple times by working on a Series
            categories = df[ratio_col].apply(self.categorize_ratio)

            # Instead groupby on a column, so assign temporary category column
            df_temp = df.copy()
            df_temp['category'] = categories

            grp = df_temp.groupby(['mode', 'poi_type', 'category'])

            summary = grp.agg(
                count_geoid=('origin_id', 'count'),
                total_weights=(report.metrics_weight, 'sum')
            ).reset_index()

            summary['threshold'] = t  

            rows.append(summary)

        result = pd.concat(rows, ignore_index=True)

        # reorder columns
        cols = ['mode', 'poi_type', 'threshold', 'category', 'count_geoid', 'total_weights']
        result = result[cols]
        return result

    def summary_info_counts_dual(self, report):
        """
            Creates a dataframe with ratios used in plot_summary_info_counts method for dual df
            Args:
                None
            Returns:
                result
        """      
        df = report.metrics_df_wide.copy()

        pre_col = 'travel_time_sec_pre'
        post_col = 'travel_time_sec_post'
        ratio_col = 'travel_time_sec_post_div_pre'
        # Compute ratio columns if missing
        # A value of NaN for dual means the nth destination is inaccessible
        if ratio_col not in df.columns:
            pre_vals = pd.to_numeric(df[pre_col], errors='coerce').astype(float)
            post_vals = pd.to_numeric(df[post_col], errors='coerce').astype(float)
            with np.errstate(divide='ignore', invalid='ignore'):
                ratio = post_vals / pre_vals
                
                ratio = np.where(
                    (pd.isnull(pre_vals) & pd.isnull(post_vals)) | ((pre_vals == 0) & (post_vals == 0)), 1.0, ratio)
                
                #Improved access for dual needs to be closer to 0 (shorter travel time is better).
                ratio = np.where(
                    pd.isnull(pre_vals) & pd.notnull(post_vals), 0, ratio)

                #Decreased access for dual needs to be greater than 0 (longer travel time is worse)
                ratio = np.where(
                    pd.isnull(post_vals) & pd.notnull(pre_vals), np.inf, ratio)
            df[ratio_col] = ratio

        # Apply category per ratio column, avoid modifying entire df multiple times by working on a Series
        categories = df[ratio_col].apply(self.categorize_ratio)

        # Instead groupby on a column, so assign temporary category column
        df_temp = df.copy()
        df_temp['category'] = categories

        grp = df_temp.groupby(['mode', 'poi_type', 'nth_destination', 'category'])

        result = grp.agg(
            count_geoid=('origin_id', 'count'),
            total_weights=(report.metrics_weight, 'sum')
        ).reset_index()
        result['threshold'] = "travel_time_sec"

        # reorder columns
        cols = ['mode', 'poi_type', 'nth_destination', 'threshold', 'category', 'count_geoid', 'total_weights']
        result = result[cols]
        return result