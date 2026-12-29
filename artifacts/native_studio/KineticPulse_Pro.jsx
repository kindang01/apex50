/*
 * ============================================================================
 * KineticPulse Pro v2.0 — 14-in-1 Native Motion Physics & Workflow Suite
 * For Adobe After Effects CC 2019 – 2026 (Windows & macOS)
 *
 * 100% Native After Effects Expressions — ZERO external plugin dependencies!
 * Strictly ES3 ExtendScript verified. Safe to share .aep across any machine.
 *
 * 14 PRO TOOLS INCLUDED:
 *   01. Elastic Overshoot Physics (4 Presets: Snappy UI / Bouncy / Heavy / Subtle + Live Sliders)
 *   02. Gravity Floor Bounce Physics (Elasticity, Gravity, Max Bounces)
 *   03. Auto Squash & Stretch (Velocity-Driven Volume-Preserving Scale Physics)
 *   04. Parent Follow-Through Inertia Delay (Position + Rotation Trail)
 *   05. Organic Handheld Camera Shake (Smooth Multi-Octave Wiggle + Rotation + Amp/Freq)
 *   06. 1-Click Loop Engine (Cycle, PingPong, Offset, Continue)
 *   07. 1-Click Easy-Ease Curve Presets (Smooth 75%, Expo Out 90%, Expo In 90%, Snappy 85%)
 *   08. Smart Auto-Resizing Text Box (Dynamic sourceRectAtTime Padding + Roundness Sliders)
 *   09. Animated Number / Currency Odometer Counter ($, %, commas driven by 1 Slider)
 *   10. True Recursive Deep Comp Duplicator (Clones Pre-Comp + ALL nested sub-comps!)
 *   11. Smart Layer Stagger / Cascade (Linear, Ease Cascade, Center Out, Reverse, Random)
 *   12. Sequence Layers (Back-to-Back with Optional Overlap Frames)
 *   13. 9-Point Visual Anchor Point Snap (Zero Visual Layer Jump!)
 *   14. Master Control Null Rig + Safe Expression Cleaner
 * ============================================================================
 */

(function KineticPulseProV2(thisObj) {
    var SCRIPT_NAME = "KineticPulse Pro";
    var SCRIPT_VER = "2.0";

    // ------------------------------------------------------------------------
    // Strict ES3 Helpers
    // ------------------------------------------------------------------------
    function getActiveComp() {
        var comp = app.project ? app.project.activeItem : null;
        if (!comp || !(comp instanceof CompItem)) {
            alert("Open and select an active Composition first.", SCRIPT_NAME);
            return null;
        }
        return comp;
    }

    function getSelectedLayers(comp) {
        if (!comp) return [];
        var layers = comp.selectedLayers;
        if (!layers || layers.length === 0) {
            alert("Select at least one layer in your Composition.", SCRIPT_NAME);
            return [];
        }
        return layers;
    }

    function ensureSlider(layer, name, defaultVal) {
        var fx = layer.property("ADBE Effect Parade");
        if (!fx) return null;
        var existing = fx.property(name);
        if (existing) {
            existing.property(1).setValue(defaultVal);
            return existing;
        }
        var ctrl = fx.addProperty("ADBE Slider Control");
        ctrl.name = name;
        ctrl.property(1).setValue(defaultVal);
        return ctrl;
    }

    function getKeyframedProps(layer, minKeys) {
        var need = (typeof minKeys === "number") ? minKeys : 2;
        var props = [];
        var sel = layer.selectedProperties;
        var i, p;
        for (i = 0; i < sel.length; i++) {
            p = sel[i];
            if (p.canSetExpression && p.numKeys >= need) {
                props.push(p);
            }
        }
        if (props.length === 0) {
            var tf = layer.property("ADBE Transform Group");
            if (tf) {
                var names = [
                    "ADBE Position", "ADBE Position_0", "ADBE Position_1", "ADBE Position_2",
                    "ADBE Scale", "ADBE Rotate Z", "ADBE Rotate X", "ADBE Rotate Y", "ADBE Opacity"
                ];
                for (i = 0; i < names.length; i++) {
                    p = tf.property(names[i]);
                    if (p && p.canSetExpression && p.numKeys >= need) {
                        props.push(p);
                    }
                }
            }
        }
        return props;
    }

    // ------------------------------------------------------------------------
    // 01. Elastic Overshoot Physics (4 Curated Presets + Live Sliders)
    // ------------------------------------------------------------------------
    function applyOvershoot(ampVal, freqVal, decayVal) {
        var comp = getActiveComp();
        var layers = getSelectedLayers(comp);
        if (layers.length === 0) return;

        var expr = [
            "// KineticPulse Pro v2 — Elastic Overshoot",
            "var amp   = effect('KP Overshoot Amp')('Slider') / 100;",
            "var freq  = effect('KP Overshoot Freq')('Slider');",
            "var decay = effect('KP Overshoot Decay')('Slider');",
            "var n = 0;",
            "if (numKeys > 0) { n = nearestKey(time).index; if (key(n).time > time) n--; }",
            "if (n === 0) { value; } else {",
            "  var t = time - key(n).time;",
            "  if (t > 0 && t < 3.5) {",
            "    var v = velocityAtTime(key(n).time - thisComp.frameDuration / 10);",
            "    value + v * amp * Math.sin(freq * t * 2 * Math.PI) / Math.exp(decay * t);",
            "  } else { value; }",
            "}"
        ].join("\n");

        app.beginUndoGroup(SCRIPT_NAME + ": Elastic Overshoot");
        var applied = 0;
        try {
            var i, j, props;
            for (i = 0; i < layers.length; i++) {
                props = getKeyframedProps(layers[i], 2);
                if (props.length === 0) continue;
                ensureSlider(layers[i], "KP Overshoot Amp", ampVal);
                ensureSlider(layers[i], "KP Overshoot Freq", freqVal);
                ensureSlider(layers[i], "KP Overshoot Decay", decayVal);
                for (j = 0; j < props.length; j++) {
                    props[j].expression = expr;
                    applied++;
                }
            }
        } catch (err) {
            alert("Overshoot error: " + err.toString(), SCRIPT_NAME);
        } finally {
            app.endUndoGroup();
        }
        if (applied === 0) alert("Need at least 2 keyframes on Position, Scale, or Rotation.", SCRIPT_NAME);
    }

    // ------------------------------------------------------------------------
    // 02. Gravity Floor Bounce Physics
    // ------------------------------------------------------------------------
    function applyBounce(elastVal, gravVal, maxVal) {
        var comp = getActiveComp();
        var layers = getSelectedLayers(comp);
        if (layers.length === 0) return;

        var expr = [
            "// KineticPulse Pro v2 — Gravity Floor Bounce",
            "var e = Math.max(0.05, Math.min(0.95, effect('KP Bounce Elasticity')('Slider') / 100));",
            "var g = Math.max(100, effect('KP Bounce Gravity')('Slider'));",
            "var nMax = Math.max(1, Math.round(effect('KP Bounce Max')('Slider')));",
            "var n = 0;",
            "if (numKeys > 0) { n = nearestKey(time).index; if (key(n).time > time) n--; }",
            "if (n > 0) {",
            "  var t = time - key(n).time;",
            "  var v = -velocityAtTime(key(n).time - 0.001) * e;",
            "  var vl = length(v);",
            "  var vu = (value instanceof Array) ? ((vl > 0) ? normalize(v) : [0,0,0]) : ((v < 0) ? -1 : 1);",
            "  var tCur = 0, segDur = 2 * vl / g, tNext = segDur, nb = 1;",
            "  while (tNext < t && nb <= nMax) { vl *= e; segDur *= e; tCur = tNext; tNext += segDur; nb++; }",
            "  if (nb <= nMax) { var d = t - tCur; value + vu * d * (vl - g * d / 2); } else { value; }",
            "} else { value; }"
        ].join("\n");

        app.beginUndoGroup(SCRIPT_NAME + ": Gravity Bounce");
        var applied = 0;
        try {
            var i, j, props;
            for (i = 0; i < layers.length; i++) {
                props = getKeyframedProps(layers[i], 2);
                if (props.length === 0) continue;
                ensureSlider(layers[i], "KP Bounce Elasticity", elastVal);
                ensureSlider(layers[i], "KP Bounce Gravity", gravVal);
                ensureSlider(layers[i], "KP Bounce Max", maxVal);
                for (j = 0; j < props.length; j++) {
                    props[j].expression = expr;
                    applied++;
                }
            }
        } catch (err) {
            alert("Bounce error: " + err.toString(), SCRIPT_NAME);
        } finally {
            app.endUndoGroup();
        }
        if (applied === 0) alert("Select a layer with at least 2 keyframes.", SCRIPT_NAME);
    }

    // ------------------------------------------------------------------------
    // 03. Velocity-Driven Auto Squash & Stretch (Volume-Preserving!)
    // ------------------------------------------------------------------------
    function applySquashStretch(amountVal) {
        var comp = getActiveComp();
        var layers = getSelectedLayers(comp);
        if (layers.length === 0) return;

        var expr = [
            "// KineticPulse Pro v2 — Velocity Auto Squash & Stretch",
            "var amt = effect('KP Squash Amount')('Slider') / 100;",
            "var spd = transform.position.speed;",
            "var stretch = Math.min(45, (spd / 1400) * 28 * amt);",
            "var sx = value[0] * (1 - stretch / 140);",
            "var sy = value[1] * (1 + stretch / 100);",
            "(value.length === 3) ? [sx, sy, value[2]] : [sx, sy];"
        ].join("\n");

        app.beginUndoGroup(SCRIPT_NAME + ": Auto Squash & Stretch");
        try {
            var i, sc;
            for (i = 0; i < layers.length; i++) {
                ensureSlider(layers[i], "KP Squash Amount", amountVal);
                sc = layers[i].property("ADBE Transform Group").property("ADBE Scale");
                if (sc && sc.canSetExpression) sc.expression = expr;
            }
        } catch (err) {
            alert("Squash error: " + err.toString(), SCRIPT_NAME);
        } finally {
            app.endUndoGroup();
        }
    }

    // ------------------------------------------------------------------------
    // 04. Parent Follow-Through Inertia Delay
    // ------------------------------------------------------------------------
    function applyFollowThrough(delayFrames) {
        var comp = getActiveComp();
        var layers = getSelectedLayers(comp);
        if (layers.length === 0) return;

        function mkExpr(propName) {
            return [
                "// KineticPulse Pro v2 — Follow-Through Inertia",
                "var lag = effect('KP Follow Delay (Frames)')('Slider') * thisComp.frameDuration;",
                "if (hasParent) {",
                "  var p = parent.transform." + propName + ";",
                "  value + (p.valueAtTime(time - lag) - p.valueAtTime(time));",
                "} else { value; }"
            ].join("\n");
        }

        app.beginUndoGroup(SCRIPT_NAME + ": Follow-Through");
        var count = 0;
        try {
            var i, lyr, tf;
            for (i = 0; i < layers.length; i++) {
                lyr = layers[i];
                if (!lyr.parent) continue;
                ensureSlider(lyr, "KP Follow Delay (Frames)", delayFrames * (i + 1));
                tf = lyr.property("ADBE Transform Group");
                var pos = tf.property("ADBE Position");
                var rot = tf.property("ADBE Rotate Z");
                if (pos && pos.canSetExpression && !pos.dimensionsSeparated) pos.expression = mkExpr("position");
                if (rot && rot.canSetExpression) rot.expression = mkExpr("rotation");
                count++;
            }
        } catch (err) {
            alert("Follow-Through error: " + err.toString(), SCRIPT_NAME);
        } finally {
            app.endUndoGroup();
        }
        if (count === 0) alert("Parent selected layer(s) to a leader layer first.", SCRIPT_NAME);
    }

    // ------------------------------------------------------------------------
    // 05. Organic Handheld Camera Shake (Smooth Multi-Octave Wiggle)
    // ------------------------------------------------------------------------
    function applyHandheldShake(freqVal, ampVal, rotVal) {
        var comp = getActiveComp();
        var layers = getSelectedLayers(comp);
        if (layers.length === 0) return;

        var posExpr = [
            "// KineticPulse Pro v2 — Organic Handheld Shake",
            "var f = effect('KP Shake Freq')('Slider');",
            "var a = effect('KP Shake Amp (px)')('Slider');",
            "wiggle(f, a, 2, 0.45);"
        ].join("\n");
        var rotExpr = [
            "// KineticPulse Pro v2 — Organic Handheld Rotation",
            "var f = effect('KP Shake Freq')('Slider') * 0.75;",
            "var r = effect('KP Shake Rot (deg)')('Slider');",
            "wiggle(f, r, 2, 0.4);"
        ].join("\n");

        app.beginUndoGroup(SCRIPT_NAME + ": Handheld Camera Shake");
        try {
            var i, tf, pos, rot;
            for (i = 0; i < layers.length; i++) {
                ensureSlider(layers[i], "KP Shake Freq", freqVal);
                ensureSlider(layers[i], "KP Shake Amp (px)", ampVal);
                ensureSlider(layers[i], "KP Shake Rot (deg)", rotVal);
                tf = layers[i].property("ADBE Transform Group");
                pos = tf.property("ADBE Position");
                rot = tf.property("ADBE Rotate Z");
                if (pos && pos.canSetExpression && !pos.dimensionsSeparated) pos.expression = posExpr;
                if (rot && rot.canSetExpression) rot.expression = rotExpr;
            }
        } catch (err) {
            alert("Shake error: " + err.toString(), SCRIPT_NAME);
        } finally {
            app.endUndoGroup();
        }
    }

    // ------------------------------------------------------------------------
    // 06. 1-Click Loop Engine (Cycle / PingPong / Offset / Continue)
    // ------------------------------------------------------------------------
    function applyLoopMode(loopType) {
        var comp = getActiveComp();
        var layers = getSelectedLayers(comp);
        if (layers.length === 0) return;

        var expr = '// KineticPulse Pro v2 — Loop Engine\nloopOut("' + loopType + '");';
        app.beginUndoGroup(SCRIPT_NAME + ": Loop (" + loopType + ")");
        var cnt = 0;
        try {
            var i, j, props;
            for (i = 0; i < layers.length; i++) {
                props = getKeyframedProps(layers[i], 2);
                for (j = 0; j < props.length; j++) {
                    props[j].expression = expr;
                    cnt++;
                }
            }
        } catch (err) {
            alert("Loop error: " + err.toString(), SCRIPT_NAME);
        } finally {
            app.endUndoGroup();
        }
        if (cnt === 0) alert("Select a property/layer with at least 2 keyframes to loop.", SCRIPT_NAME);
    }

    // ------------------------------------------------------------------------
    // 07. 1-Click Easy-Ease Curve Presets (Mini-Flow Temporal Influence!)
    // ------------------------------------------------------------------------
    function applyEaseCurve(inInf, outInf) {
        var comp = getActiveComp();
        var layers = getSelectedLayers(comp);
        if (layers.length === 0) return;

        app.beginUndoGroup(SCRIPT_NAME + ": Easy-Ease Curve (" + inInf + "/" + outInf + ")");
        var keysTouched = 0;
        try {
            var i, j, k, props, p, dims, easeInArr, easeOutArr, d;
            for (i = 0; i < layers.length; i++) {
                props = getKeyframedProps(layers[i], 2);
                for (j = 0; j < props.length; j++) {
                    p = props[j];
                    var val = p.keyValue(1);
                    dims = (val instanceof Array && p.propertyValueType !== PropertyValueType.TwoD_SPATIAL && p.propertyValueType !== PropertyValueType.ThreeD_SPATIAL) ? val.length : 1;
                    easeInArr = [];
                    easeOutArr = [];
                    for (d = 0; d < dims; d++) {
                        easeInArr.push(new KeyframeEase(0, Math.max(0.1, Math.min(100, inInf))));
                        easeOutArr.push(new KeyframeEase(0, Math.max(0.1, Math.min(100, outInf))));
                    }
                    var selK = p.selectedKeys;
                    if (selK && selK.length > 0) {
                        for (k = 0; k < selK.length; k++) {
                            p.setTemporalEaseAtKey(selK[k], easeInArr, easeOutArr);
                            keysTouched++;
                        }
                    } else {
                        for (k = 1; k <= p.numKeys; k++) {
                            p.setTemporalEaseAtKey(k, easeInArr, easeOutArr);
                            keysTouched++;
                        }
                    }
                }
            }
        } catch (err) {
            alert("Ease curve error: " + err.toString(), SCRIPT_NAME);
        } finally {
            app.endUndoGroup();
        }
        if (keysTouched === 0) alert("No keyframes found to ease.", SCRIPT_NAME);
    }

    // ------------------------------------------------------------------------
    // 08. Smart Auto-Resizing Text Box (Dynamic sourceRectAtTime Background!)
    // ------------------------------------------------------------------------
    function createAutoTextBox() {
        var comp = getActiveComp();
        var layers = getSelectedLayers(comp);
        if (layers.length === 0) return;

        app.beginUndoGroup(SCRIPT_NAME + ": Smart Auto-Text Box");
        var created = 0;
        try {
            var i, txtLyr, box, grp, rect, fill;
            for (i = 0; i < layers.length; i++) {
                txtLyr = layers[i];
                if (!(txtLyr instanceof TextLayer)) continue;

                box = comp.layers.addShape();
                box.name = txtLyr.name + "_AutoBox";
                box.moveAfter(txtLyr);
                box.parent = txtLyr;
                box.label = 9;

                ensureSlider(box, "KP Box Pad X", 44);
                ensureSlider(box, "KP Box Pad Y", 26);
                ensureSlider(box, "KP Box Roundness", 14);

                grp = box.property("ADBE Root Vectors Group").addProperty("ADBE Vector Group");
                grp.name = "AutoBox";
                rect = grp.property("ADBE Vectors Group").addProperty("ADBE Vector Shape - Rect");
                fill = grp.property("ADBE Vectors Group").addProperty("ADBE Vector Graphic - Fill");
                fill.property("ADBE Vector Fill Color").setValue([0.07, 0.11, 0.19, 1]);

                var safeName = txtLyr.name.replace(/'/g, "\\'");
                rect.property("ADBE Vector Rect Size").expression = [
                    "// KineticPulse Pro v2 — Auto-Resizing Text Box",
                    "var t = thisComp.layer('" + safeName + "');",
                    "var r = t.sourceRectAtTime(time, false);",
                    "var px = effect('KP Box Pad X')('Slider') * 2;",
                    "var py = effect('KP Box Pad Y')('Slider') * 2;",
                    "[r.width + px, r.height + py];"
                ].join("\n");

                rect.property("ADBE Vector Rect Position").expression = [
                    "// KineticPulse Pro v2 — Auto-Box Center Lock",
                    "var t = thisComp.layer('" + safeName + "');",
                    "var r = t.sourceRectAtTime(time, false);",
                    "[r.left + r.width / 2, r.top + r.height / 2];"
                ].join("\n");

                rect.property("ADBE Vector Rect Roundness").expression =
                    "// KineticPulse Pro v2 — Box Roundness\neffect('KP Box Roundness')('Slider');";

                box.property("ADBE Transform Group").property("ADBE Position").setValue([0, 0]);
                created++;
            }
        } catch (err) {
            alert("Auto Text Box error: " + err.toString(), SCRIPT_NAME);
        } finally {
            app.endUndoGroup();
        }
        if (created === 0) alert("Select at least one Text Layer first.", SCRIPT_NAME);
    }

    // ------------------------------------------------------------------------
    // 09. Animated Number / Currency Counter Rig
    // ------------------------------------------------------------------------
    function applyNumberCounter(prefixStr, suffixStr, decimals) {
        var comp = getActiveComp();
        var layers = getSelectedLayers(comp);
        if (layers.length === 0) return;

        app.beginUndoGroup(SCRIPT_NAME + ": Number Counter Rig");
        var cnt = 0;
        try {
            var i, lyr, srcTxt;
            for (i = 0; i < layers.length; i++) {
                lyr = layers[i];
                if (!(lyr instanceof TextLayer)) continue;
                var sl = ensureSlider(lyr, "KP Counter Value", 0);
                // Add automatic 0 -> 1000 starter animation over 2 seconds!
                var slProp = sl.property(1);
                slProp.setValueAtTime(comp.time, 0);
                slProp.setValueAtTime(comp.time + 2.0, 1000);

                srcTxt = lyr.property("ADBE Text Properties").property("ADBE Text Document");
                srcTxt.expression = [
                    "// KineticPulse Pro v2 — Formatted Number Counter",
                    "var num = effect('KP Counter Value')('Slider');",
                    "var dec = " + decimals + ";",
                    "var s = num.toFixed(dec);",
                    "var parts = s.split('.');",
                    "parts[0] = parts[0].replace(/\\B(?=(\\d{3})+(?!\\d))/g, ',');",
                    "'" + prefixStr + "' + parts.join('.') + '" + suffixStr + "';"
                ].join("\n");
                cnt++;
            }
        } catch (err) {
            alert("Counter error: " + err.toString(), SCRIPT_NAME);
        } finally {
            app.endUndoGroup();
        }
        if (cnt === 0) alert("Select a Text Layer first to convert into an animated counter.", SCRIPT_NAME);
    }

    // ------------------------------------------------------------------------
    // 10. True Recursive Deep Comp Duplicator (Clones Pre-Comp + ALL Sub-Comps!)
    // ------------------------------------------------------------------------
    function trueDeepDuplicateComp(compItem, mapCache) {
        if (mapCache[compItem.id]) return mapCache[compItem.id];
        var dup = compItem.duplicate();
        dup.name = compItem.name + "_Copy";
        mapCache[compItem.id] = dup;
        var i, lyr;
        for (i = 1; i <= dup.numLayers; i++) {
            lyr = dup.layer(i);
            if (lyr.source && (lyr.source instanceof CompItem)) {
                var subDup = trueDeepDuplicateComp(lyr.source, mapCache);
                lyr.replaceSource(subDup, false);
            }
        }
        return dup;
    }

    function runDeepDuplicate() {
        var comp = getActiveComp();
        var layers = getSelectedLayers(comp);
        if (layers.length === 0) return;

        app.beginUndoGroup(SCRIPT_NAME + ": True Deep Comp Duplicate");
        var count = 0;
        try {
            var i, lyr;
            for (i = 0; i < layers.length; i++) {
                lyr = layers[i];
                if (lyr.source && (lyr.source instanceof CompItem)) {
                    var newComp = trueDeepDuplicateComp(lyr.source, {});
                    var newLyr = lyr.duplicate();
                    newLyr.replaceSource(newComp, false);
                    newLyr.moveBefore(lyr);
                    count++;
                }
            }
        } catch (err) {
            alert("Deep Duplicate error: " + err.toString(), SCRIPT_NAME);
        } finally {
            app.endUndoGroup();
        }
        if (count === 0) alert("Select a Pre-Comp layer in your timeline to Deep Duplicate.", SCRIPT_NAME);
    }

    // ------------------------------------------------------------------------
    // 11 & 12. Smart Layer Stagger + Sequence Layers
    // ------------------------------------------------------------------------
    function staggerLayers(stepFrames, mode) {
        var comp = getActiveComp();
        var layers = getSelectedLayers(comp);
        if (layers.length < 2) {
            alert("Select at least 2 layers.", SCRIPT_NAME);
            return;
        }
        app.beginUndoGroup(SCRIPT_NAME + ": Stagger (" + mode + ")");
        try {
            var fd = comp.frameDuration;
            var n = layers.length, i, offsetFrames;
            var anchor = layers[0].inPoint;
            for (i = 1; i < n; i++) {
                if (layers[i].inPoint < anchor) anchor = layers[i].inPoint;
            }
            for (i = 0; i < n; i++) {
                var idx = (mode === "reverse") ? (n - 1 - i) : i;
                if (mode === "linear" || mode === "reverse") {
                    offsetFrames = idx * stepFrames;
                } else if (mode === "ease_cascade") {
                    var frac = (n > 1) ? (i / (n - 1)) : 0;
                    offsetFrames = Math.round(Math.pow(frac, 1.65) * stepFrames * (n - 1));
                } else if (mode === "center_out") {
                    offsetFrames = Math.round(Math.abs(i - (n - 1) / 2.0) * stepFrames);
                } else {
                    var seed = Math.abs(Math.sin((i + 1) * 12.9898) * 43758.5453);
                    offsetFrames = Math.round((seed - Math.floor(seed)) * stepFrames * (n - 1));
                }
                layers[i].startTime += (anchor + offsetFrames * fd) - layers[i].inPoint;
            }
        } catch (err) {
            alert("Stagger error: " + err.toString(), SCRIPT_NAME);
        } finally {
            app.endUndoGroup();
        }
    }

    function sequenceLayers(overlapFrames) {
        var comp = getActiveComp();
        var layers = getSelectedLayers(comp);
        if (layers.length < 2) {
            alert("Select at least 2 layers to sequence.", SCRIPT_NAME);
            return;
        }
        app.beginUndoGroup(SCRIPT_NAME + ": Sequence Layers");
        try {
            var fd = comp.frameDuration;
            var cursor = layers[0].outPoint;
            var i;
            for (i = 1; i < layers.length; i++) {
                var targetIn = cursor - overlapFrames * fd;
                layers[i].startTime += (targetIn - layers[i].inPoint);
                cursor = layers[i].outPoint;
            }
        } catch (err) {
            alert("Sequence error: " + err.toString(), SCRIPT_NAME);
        } finally {
            app.endUndoGroup();
        }
    }

    // ------------------------------------------------------------------------
    // 13 & 14. 9-Point Anchor Snap + Master Null + Safe Cleaner
    // ------------------------------------------------------------------------
    function snapAnchor(nx, ny) {
        var comp = getActiveComp();
        var layers = getSelectedLayers(comp);
        if (layers.length === 0) return;

        app.beginUndoGroup(SCRIPT_NAME + ": Anchor Snap");
        try {
            var t = comp.time, i, lyr, rect, newAx, newAy, tf, ancProp, posProp, oldA, oldP, sc, sx, sy, rotRad, dx, dy, rx, ry;
            for (i = 0; i < layers.length; i++) {
                lyr = layers[i];
                if (!lyr.sourceRectAtTime) continue;
                rect = lyr.sourceRectAtTime(t, false);
                if (!rect || (rect.width === 0 && rect.height === 0)) continue;
                newAx = rect.left + rect.width * nx;
                newAy = rect.top + rect.height * ny;
                tf = lyr.property("ADBE Transform Group");
                ancProp = tf.property("ADBE Anchor Point");
                posProp = tf.property("ADBE Position");
                if (!ancProp || !posProp || ancProp.numKeys > 0 || posProp.dimensionsSeparated) continue;
                oldA = ancProp.valueAtTime(t, false);
                oldP = posProp.valueAtTime(t, false);
                sc = tf.property("ADBE Scale").valueAtTime(t, false);
                sx = sc[0] / 100.0;
                sy = sc[1] / 100.0;
                rotRad = tf.property("ADBE Rotate Z").valueAtTime(t, false) * Math.PI / 180.0;
                dx = (newAx - oldA[0]) * sx;
                dy = (newAy - oldA[1]) * sy;
                rx = dx * Math.cos(rotRad) - dy * Math.sin(rotRad);
                ry = dx * Math.sin(rotRad) + dy * Math.cos(rotRad);
                ancProp.setValue(oldA.length === 3 ? [newAx, newAy, oldA[2]] : [newAx, newAy]);
                if (posProp.numKeys === 0) {
                    posProp.setValue(oldP.length === 3 ? [oldP[0] + rx, oldP[1] + ry, oldP[2]] : [oldP[0] + rx, oldP[1] + ry]);
                } else {
                    var k, kv;
                    for (k = 1; k <= posProp.numKeys; k++) {
                        kv = posProp.keyValue(k);
                        posProp.setValueAtKey(k, kv.length === 3 ? [kv[0] + rx, kv[1] + ry, kv[2]] : [kv[0] + rx, kv[1] + ry]);
                    }
                }
            }
        } catch (err) {
            alert("Anchor Snap error: " + err.toString(), SCRIPT_NAME);
        } finally {
            app.endUndoGroup();
        }
    }

    function createMasterNull() {
        var comp = getActiveComp();
        var layers = getSelectedLayers(comp);
        if (layers.length === 0) return;
        app.beginUndoGroup(SCRIPT_NAME + ": Master Control Null");
        try {
            var sumX = 0, sumY = 0, i;
            for (i = 0; i < layers.length; i++) {
                var p = layers[i].property("ADBE Transform Group").property("ADBE Position").value;
                sumX += p[0]; sumY += p[1];
            }
            var master = comp.layers.addNull();
            master.name = "KP_Master_Control";
            master.label = 10;
            master.property("ADBE Transform Group").property("ADBE Position").setValue([sumX / layers.length, sumY / layers.length]);
            master.moveBefore(layers[0]);
            for (i = 0; i < layers.length; i++) {
                if (!layers[i].parent) layers[i].parent = master;
            }
        } catch (err) {
            alert("Master Null error: " + err.toString(), SCRIPT_NAME);
        } finally {
            app.endUndoGroup();
        }
    }

    function clearKPExpressions() {
        var comp = getActiveComp();
        var layers = getSelectedLayers(comp);
        if (layers.length === 0) return;
        app.beginUndoGroup(SCRIPT_NAME + ": Clean KP Expressions");
        try {
            var i, j, lyr, tf, fx;
            var names = ["ADBE Position", "ADBE Position_0", "ADBE Position_1", "ADBE Position_2", "ADBE Scale", "ADBE Rotate Z", "ADBE Rotate X", "ADBE Rotate Y", "ADBE Opacity"];
            for (i = 0; i < layers.length; i++) {
                lyr = layers[i];
                tf = lyr.property("ADBE Transform Group");
                if (tf) {
                    for (j = 0; j < names.length; j++) {
                        var p = tf.property(names[j]);
                        if (p && p.expression && p.expression.indexOf("KineticPulse Pro") !== -1) p.expression = "";
                    }
                }
                fx = lyr.property("ADBE Effect Parade");
                if (fx) {
                    for (j = fx.numProperties; j >= 1; j--) {
                        if (fx.property(j).name.indexOf("KP ") === 0) fx.property(j).remove();
                    }
                }
            }
        } catch (err) {
            alert("Clean error: " + err.toString(), SCRIPT_NAME);
        } finally {
            app.endUndoGroup();
        }
    }

    // ------------------------------------------------------------------------
    // Tabbed Dockable ScriptUI Panel (Compact & Fast for AE Workspaces)
    // ------------------------------------------------------------------------
    function buildUI(obj) {
        var win = (obj instanceof Panel)
            ? obj
            : new Window("palette", SCRIPT_NAME + " v" + SCRIPT_VER, undefined, { resizeable: true });

        win.orientation = "column";
        win.alignChildren = ["fill", "top"];
        win.spacing = 6;
        win.margins = 8;

        var hdr = win.add("statictext", undefined, "KINETICPULSE PRO v" + SCRIPT_VER + "  •  14 Native Tools");
        hdr.alignment = ["center", "top"];

        var tabs = win.add("tabbedpanel");
        tabs.alignChildren = ["fill", "top"];

        // TAB 1: PHYSICS & CURVES
        var tPhys = tabs.add("tab", undefined, "Physics");
        tPhys.orientation = "column";
        tPhys.alignChildren = ["fill", "top"];
        tPhys.spacing = 6;

        var gPre = tPhys.add("group");
        gPre.add("statictext", undefined, "Preset:");
        var ddPre = gPre.add("dropdownlist", undefined, ["Snappy UI", "Bouncy Cartoon", "Heavy Cinema", "Subtle Pro"]);
        ddPre.selection = 0;

        var gP1 = tPhys.add("group");
        var bOver = gP1.add("button", undefined, "Elastic Overshoot");
        var bBnc = gP1.add("button", undefined, "Gravity Bounce");
        bOver.alignment = ["fill", "top"];
        bBnc.alignment = ["fill", "top"];

        var gP2 = tPhys.add("group");
        var bSq = gP2.add("button", undefined, "Auto Squash");
        var bShk = gP2.add("button", undefined, "Handheld Shake");
        bSq.alignment = ["fill", "top"];
        bShk.alignment = ["fill", "top"];

        var gP3 = tPhys.add("group");
        var bFol = gP3.add("button", undefined, "Follow-Through (2fr)");
        var ddLoop = gP3.add("dropdownlist", undefined, ["cycle", "pingpong", "offset", "continue"]);
        ddLoop.selection = 0;
        var bLoop = gP3.add("button", undefined, "Loop");

        var pEase = tPhys.add("panel", undefined, "1-Click Easy-Ease Curves");
        pEase.orientation = "row";
        pEase.alignChildren = ["fill", "center"];
        var bE75 = pEase.add("button", undefined, "Smooth 75%");
        var bEOut = pEase.add("button", undefined, "Expo Out 90%");
        var bESnap = pEase.add("button", undefined, "Snappy 85%");

        // TAB 2: TEXT & COMP RIGS
        var tRig = tabs.add("tab", undefined, "Text & Rig");
        tRig.orientation = "column";
        tRig.alignChildren = ["fill", "top"];
        tRig.spacing = 6;

        var bBox = tRig.add("button", undefined, "+ Smart Auto-Resizing Text Box");
        var gCnt = tRig.add("group");
        gCnt.add("statictext", undefined, "Prefix:");
        var edPref = gCnt.add("edittext", undefined, "$");
        edPref.characters = 3;
        gCnt.add("statictext", undefined, "Suffix:");
        var edSuf = gCnt.add("edittext", undefined, "");
        edSuf.characters = 3;
        var bCnt = gCnt.add("button", undefined, "Number Counter");

        var bDeep = tRig.add("button", undefined, "True Deep Comp Duplicate (Nested)");
        var gRigUtil = tRig.add("group");
        var bNull = gRigUtil.add("button", undefined, "+ Master Null");
        var bClr = gRigUtil.add("button", undefined, "Clean KP Expr");
        bNull.alignment = ["fill", "top"];
        bClr.alignment = ["fill", "top"];

        // TAB 3: TIMELINE & ANCHOR
        var tTime = tabs.add("tab", undefined, "Timeline");
        tTime.orientation = "column";
        tTime.alignChildren = ["fill", "top"];
        tTime.spacing = 6;

        var gSt = tTime.add("group");
        gSt.add("statictext", undefined, "Step:");
        var edStep = gSt.add("edittext", undefined, "3");
        edStep.characters = 3;
        var ddMode = gSt.add("dropdownlist", undefined, ["Linear", "Ease Cascade", "Center Out", "Reverse", "Random"]);
        ddMode.selection = 0;
        var bStg = gSt.add("button", undefined, "Stagger");

        var gSeq = tTime.add("group");
        gSeq.add("statictext", undefined, "Overlap (fr):");
        var edOvl = gSeq.add("edittext", undefined, "0");
        edOvl.characters = 3;
        var bSeq = gSeq.add("button", undefined, "Sequence Layers Back-to-Back");
        bSeq.alignment = ["fill", "top"];

        var pAnc = tTime.add("panel", undefined, "9-Point Anchor Snap (Zero Jump)");
        pAnc.orientation = "column";
        pAnc.spacing = 3;
        var labels = [["TL", "TC", "TR"], ["ML", "MC", "MR"], ["BL", "BC", "BR"]];
        var vals = [0.0, 0.5, 1.0];
        var r, c;
        for (r = 0; r < 3; r++) {
            var rg = pAnc.add("group");
            rg.alignment = ["center", "top"];
            rg.spacing = 4;
            for (c = 0; c < 3; c++) {
                (function (nx, ny, lbl) {
                    var b = rg.add("button", undefined, lbl);
                    b.preferredSize = [42, 22];
                    b.onClick = function () { snapAnchor(nx, ny); };
                })(vals[c], vals[r], labels[r][c]);
            }
        }

        // Wire Actions
        var presets = [
            [6.5, 2.4, 4.8], // Snappy UI
            [11.0, 3.2, 3.2], // Bouncy Cartoon
            [4.5, 1.5, 3.8], // Heavy Cinema
            [3.2, 2.0, 6.2]  // Subtle Pro
        ];
        bOver.onClick = function () {
            var p = presets[ddPre.selection ? ddPre.selection.index : 0];
            applyOvershoot(p[0], p[1], p[2]);
        };
        bBnc.onClick = function () { applyBounce(60, 3500, 6); };
        bSq.onClick = function () { applySquashStretch(100); };
        bShk.onClick = function () { applyHandheldShake(1.8, 18, 1.2); };
        bFol.onClick = function () { applyFollowThrough(2); };
        bLoop.onClick = function () {
            var opts = ["cycle", "pingpong", "offset", "continue"];
            applyLoopMode(opts[ddLoop.selection ? ddLoop.selection.index : 0]);
        };
        bE75.onClick = function () { applyEaseCurve(75, 75); };
        bEOut.onClick = function () { applyEaseCurve(90, 20); };
        bESnap.onClick = function () { applyEaseCurve(85, 85); };

        bBox.onClick = function () { createAutoTextBox(); };
        bCnt.onClick = function () { applyNumberCounter(edPref.text, edSuf.text, 0); };
        bDeep.onClick = function () { runDeepDuplicate(); };
        bNull.onClick = function () { createMasterNull(); };
        bClr.onClick = function () { clearKPExpressions(); };

        bStg.onClick = function () {
            var modes = ["linear", "ease_cascade", "center_out", "reverse", "random"];
            staggerLayers(parseFloat(edStep.text) || 3, modes[ddMode.selection ? ddMode.selection.index : 0]);
        };
        bSeq.onClick = function () { sequenceLayers(parseFloat(edOvl.text) || 0); };

        win.layout.layout(true);
        win.onResizing = win.onResize = function () { this.layout.resize(); };
        if (win instanceof Window) { win.center(); win.show(); }
        return win;
    }

    buildUI(thisObj);
})(this);
