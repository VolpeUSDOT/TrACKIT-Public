# Network Edit Instructions

This page describes how to make manual edits to the scenario network after running [Step 2B](step2/#step-2b-make-manual-edits-to-the-scenario-network) and before running [Step 2C](step2/#step-2c-integrate-manual-edits-into-scenario-network). Following the order of these instructions is recommended to improve the efficiency of the editing process. **Note that only the scenario network *links* dataset needs to be manually adjusted.** The scenario network *nodes* dataset does not need to be manually adjusted, as these will be updated in the next step in the toolbox, which will automatically integrate your changes into the network and generate a final network dataset that is ready for analysis.

!!! info "**Note!**"
    If you are only interested in measuring existing access conditions and do not have a specific infrastructure project in mind, you can skip the network editing step and move to [Step 2C](step2/#step-2c-integrate-manual-edits-into-scenario-network).

## Part 1: Prepare Network Layer for Editing
First, get your "Scenario Network Ways" layer ready for editing. The TrACKIT Team recommends that, if you are collaborating with team members on network edits, you make a copy of the "scenario_network_ways" layer located in your scenario’s geodatabase and publish it to ArcGIS Online (AGO). This will create a feature service layer that can be shared in an AGO Group with other contributors. This allows editing responsibilities to be shared and synced on AGO.

If you are managing edits on your own, you may simply edit your local copy of "Scenario Network Ways" in the map that was generated in [Step 2B](step2/#step-2b-make-manual-edits-to-the-scenario-network). (Also note: If you make editing mistakes and find yourself needing to start over at some point, it is always possible to re-run Steps [2A](step2/#step-2a-create-or-copy-project-scenario-dataset) and [2B](step2/#step-2b-make-manual-edits-to-the-scenario-network) to re-generate a fresh version of the scenario dataset at any time.)

Once the "Scenario Network Ways" layer is displayed on the map, open the Edit tab in ArcGIS Pro. Turn on "Snapping" with standard vertex and edge parameters active.

## Part 2: Mark Links that are <strong style="color: #FF0000;">Removed</strong> in the Scenario
If the scenario will result in the removal of any links from the network, **flag any features that are removed with a value of "REMOVED" in the "Scenario Action" field.** Do not, however, delete these links from the network, as this would exclude them from the pre-/post- comparison entirely.

You may also change "Exists in Scenario Network" to "No" for those links, while keeping "Exists in Original Network" set to "Yes". (Note: While it is a good practice to keep these two fields updated whenever you update the "Scenario Action" field, if your forget to switch "Exists in Scenario Network" to "No" for links tagged with the "REMOVED" action, the TrACKIT tool will automatically correct this for you in the next toolbox step.)

For any links that will not be removed or have attributes adjusted, check that "Exists in Scenario Network" is equal to "Yes". This is the default value assigned to all links when the scenario is generated, based on the assumption that most of the network configuration will remain unchanged in a given scenario. No additional work is required on your part to address unchanged links.

## Part 3: Draw <strong style="color: #0070FF;">New</strong> Links for Additional Infrastructure
If the project will result in new links to the network, draw these using the "Create Features" function under the "Edit" ribbon. Ensure "Snapping" is on. Use "Scenario Network Ways" as the template. **It is crucial to make sure that any newly drawn features have a value of "NEW" in the "Scenario Action" field**, as this value is used in [Step 2C](step2/#step-2c-integrate-manual-edits-into-scenario-network) to prepare your scenario for analysis. These new links should also be marked as "Exists in Original Network" = "No" and "Exists in Scenario Network" = "Yes".

When drawing a new link, you should **use the basic "Line" option in the "Create Features" tool** to draw new features. (Note: *Never* use the "Split" option when drawing new network links, as this can cause attributes to be deleted from existing network links when new links are drawn on top of them. *Always* use the basic "Line" option for creating new links in your scenario.) Your approach to drawing the link depends on how the new link should connect with the rest of the travel network:

- **Option 1: Link *with* connection to intersecting network links:** Generally, you will want your newly drawn lines to connect to other lines in your network. When this is the case, any newly drawn link and its connecting links *must* share a vertex. This shared vertex is the condition used by the tool to create new network node connections that allow travel flow between links. As you draw the new link, click your mouse to create new vertices along the link where it meets any intersecting line where connection is desired. These vertices should snap to the intersecting lines, since you turned "Snapping" on in [Part 1](network_edits/#part-1-prepare-network-layer-for-editing). When you are done drawing, click the green checkbox to "Finish."

    Because the shared vertices condition requires **both** the newly drawn link **and** any connecting link to have a vertex at the exact same location, it is imperative to **check that there is also a shared vertex on all links that intersect your new link, if a connection between them is desired**. To check where vertices exist, use the "Edit Vertices" tool that can be opened from the "Edit" ribbon.

    Then, select and inspect each of the links that the new line intersects and then ensure that these links have their own vertices at the intersection with the new line. For example, the images below show how you would add a vertex to an existing road (highlighted in light blue with existing vertices visible) to make sure it connects with a new link (coming from the southeast corner, highlighted in dark blue). 

    <div style="display: flex; justify-content: space-between; text-align: center;">
    <div style="width: 49%;">
        <strong style="display: block; margin-bottom: 7px; font-size: 85%;">Before adding shared vertex</strong>
        <img src="./media/image14.png" alt="Before adding shared vertex with new link" style="border: 1.5px solid black; width: 93.9%;">
    </div>
    
    <div style="width: 49%;">
        <strong style="display: block; margin-bottom: 7px; font-size: 85%;">After adding shared vertex</strong>
        <img src="./media/image15.png" alt="After adding shared vertex with new link" style="border: 1.5px solid black; width: 100%;">
    </div>
    </div>

    If a new link needs to intersect with two fully overlapping links in the existing travel network—which is often the case when a reversed link has been auto-generated on top of a one-way link—each separate link in the existing network must have a shared vertex added to it separately to ensure both links connect with the new link. To check and edit each link separately, you will need to select a single link at a time in the "Edit Vertices" selection pane, then proceed to add required vertices for each separate link.

    !!! info "**Key point**"
        Wherever two or more connected network links cross, **each** of the links should have a vertex at the exact same location. Otherwise, there will be **no** connection between them in the network.

- **Option 2: Link *without* connection to intersecting network links:** In some instances, you may want your newly drawn line to travel over or under an existing feature, meaning you do *not* want connectivity between your new link and other network links. This may be the case when two links in the network are at a separated grade, such as a road crossing over a trail or a freeway interchange. In this case, simply draw your new links such that their vertices that *do not* overlap with another link’s vertices wherever connectivity isn't desired.

## Part 4: <strong style="color: #A900E6;">Update</strong> Link Attributes or Geometries
If a link’s attributes or geometry change as part of your scenario, **edit the existing link directly and mark it as "UPDATED" in the "Scenario Action" field**. For example, use "UPDATED" when changing modal access, adjusting speeds, or modifying the shape of an existing link. See [Part 5](network_edits/#part-5-assign-link-attribute-values) below for instructions on adjusting link attributes.

TrACKIT uses a separate feature class—"scenario_network_ways_baseline_reference"—to preserve the original version of the travel network against which to compare your updates. During Step 2C, each link marked "UPDATED" is converted into two analysis links: one version representing the updated scenario condition you have edited manually, and one representing the original baseline condition, which the tool auto-copies for you in its original format from the "scenario_network_ways_baseline_reference" feature class into the final integrated network that is ready for analysis.

[Step 2C](step2/#step-2c-integrate-manual-edits-into-scenario-network) automatically assigns each version of the updated links with correct "Exists in Original Network" and "Exists in Scenario Network" values. The baseline version is assigned "Exists in Original Network" = "Yes" and "Exists in Scenario Network" = "No". The updated version is assigned "Exists in Original Network" = "No" and "Exists in Scenario Network" = "Yes".

Remember that **it is crucial to flag any links with updated attributes and/or geometry with a value of "UPDATED" in the "Scenario Action" field**, as this information is used in [Step 2C](step2/#step-2c-integrate-manual-edits-into-scenario-network) to generate an analysis-ready network.

When you are finished updating links, **always remember to save your edits by clicking "Save" in the "Edit" tab**.

## Part 5: Assign Link Attribute Values
For newly drawn or updated links, assign attribute values for the fields in the table below. Note that **ID fields (Link ID, From Node ID, To Node ID) should NEVER be edited**; the next step in the toolbox will assign or reassign new values to these ID fields, as needed, if they are affected by your scenario edits. If you prefer to use the default speeds and modes for each highway type, you may leave the speed and modal flag fields blank; the tool will intelligently auto-populate them using the "Original Tag Label" (highway) field as a reference. More details are available in [Network Attribute Assignment Rules](network_assignment_rules/#2-manual-edit-integration-defaults-auto-population).

| Field Alias | Field Name | Values |
| :--- | :--- | :--- |
| Original Tag Label | highway | See [Network Attribute Assignment Rules](network_assignment_rules/osm-attribute-assignment-rules) |
| Way is a Motorway | is_motorway | "No" if not a motorway, "Yes" if it is |
| Segment is Oneway | oneway | "No" or "Yes" (Note: NULL values are automatically interpreted as "No".) |
| Personal Vehicle Mode | vehicle | "No" if blocked, "Yes" if permitted |
| Freight Truck Mode | Truck | "No" if blocked, "Yes" if permitted |
| Pedestrian Mode | pedestrian | "No" if blocked, "Yes" if permitted |
| Bicycle Mode | bike | "No" if blocked, "Yes" if permitted |
| Low-Stress Walking Mode | p_pedestrian | "No" if high stress, "Yes" if low stress |
| Low-Stress Bicycle Mode | p_bike | "No" if high stress, "Yes" if low stress |
| Speed for Vehicle | speed_vehicle | See [Network Attribute Assignment Rules](network_assignment_rules/osm-attribute-assignment-rules) |
| Speed for Walking | speed_pedestrian | 3 mph |
| Speed for Bicycle | speed_bike | 10 mph normal / 3 mph on foot path |
| Exists in Original Network | prenetwork | "No" if newly drawn or a new version of updated link, "Yes" otherwise |
| Exists in Scenario Network | postnetwork | "No" if removed or old version of updated link, "Yes" otherwise |
| Scenario Action | action | NULL, "UPDATED", "NEW", or "REMOVED" |

## Part 6: Final Checks
Conduct a final review to ensure that the drawing rules listed below have been adhered to. Also, make sure to check for modal continuity within the network. For example, if you are creating a new link for pedestrians ("Pedestrian Mode" = "Yes"), check that each endpoint of the new link shares a vertex with at least one other link that is labeled as "Pedestrian Mode" = "Yes". **Do not leave "Original Tag Label" values set as Null or blank on new links**, as this will result in the tool failing. **It is also important to make sure any allowed modes have a non-zero speed set**, or downstream tools will fail.

## Manual Edits Quick Guide

| Network Change | Update Process |
| :--- | :--- |
| A network link is entirely removed | 1. Mark the feature as "REMOVED" in the "Scenario Action" field. <br>2. Put a "No" in the "Exists in Scenario Network" field. |
| A new network link is added | 1. Draw the new link following the vertices rules. <br>2. Mark the new link as "NEW" in the "Scenario Action" field. <br>3. Assign the new link "Exists in Original Network" = "No" and "Exists in Scenario Network" = "Yes". |
| A network link undergoes configuration changes | 1. Adjust the attribute fields of the link undergoing changes. <br>2. Mark the link as "UPDATED" in the "Scenario Action" field. |
| A network link geometry is altered | 1. Modify the link to reflect the updated geometry. <br>2. Mark the link as "UPDATED" in the "Scenario Action" field.|

!!! info ""
    ##Important Editing Tips { style="margin-top: 0.5rem;" }

    - **Do not delete any links.** The proper way to indicate the removal of a link as the result of a scenario is to mark the link as "REMOVED" in the "Scenario Action" field, with "Exists in Original Network" = "Yes" and "Exists in Scenario Network" = "No". The link itself should **never** be deleted from the feature class.
    - **Do not edit IDs.** Do not make any changes whatsoever to the Link ID, From Node ID, or To Node ID fields. These fields are automatically adjusted by [Step 2C](step2.md#step-2c-integrate-manual-edits-into-scenario-network) as needed, and manually editing them will cause errors.
    - **Connect new links to existing links at shared vertices if connectivity is desired.** New links should have vertices that coincide with vertices on existing links to maintain network connectivity. Users should check that there is a shared vertex on *all* links where a connection is desired. New links should also be assigned a "NEW" value in the "Scenario Action" (action) field.
    - **Do not create shared vertices between links where a junction is not desired.** For example, flyover ramps should not share vertices with the streets beneath them, as this would incorrectly imply a connection.
    - **Every change in facility configuration should be drawn as a separate link.** When drawing new links, identify all locations where a facility configuration change occurs (e.g., a sidewalk becomes present or absent, a bike lane becomes present or absent). You will then assign attributes to these new links to represent the configuration specific to that link.
    - **One-way links should be drawn in the direction of travel** to ensure that "to" and "from" nodes are properly assigned.
    - **Do not correct fundamental inaccuracies in the scenario network.** If you catch any network omissions or inaccuracies, do not make any edits at this stage to the scenario network. Instead, go back to [Step 1B](step1/#step-1b-prepare-network-data-from-osm) and make network edits to the "project_network_ways" and "project_network_nodes" feature classes so your corrections can be applied consistently downstream across all scenarios within your project.
    - **Remember to save edits when finished.**

[Continue to Step 2C](step2.md#step-2c-integrate-manual-edits-into-scenario-network){: .md-button style="font-size: 1.5em; padding: 0.8rem 2rem; display: block; width: max-content; margin: 2rem auto; background-color: #eeeeee; border: 2px solid black; color: black;" }
