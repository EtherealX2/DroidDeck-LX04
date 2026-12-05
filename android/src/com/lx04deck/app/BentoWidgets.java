package com.lx04deck.app;

import android.animation.ValueAnimator;
import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.LinearGradient;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.RadialGradient;
import android.graphics.Rect;
import android.graphics.RectF;
import android.graphics.Shader;
import android.graphics.Typeface;
import android.view.MotionEvent;
import android.view.View;
import android.view.ViewGroup;
import android.view.animation.DecelerateInterpolator;

/**
 * Custom lightweight Bento Grid & Canvas widgets for LX04 (800x480 / 512MB RAM).
 */
public class BentoWidgets {

    /**
     * Exact Bento grid layout supporting row/col and rowSpan/colSpan.
     */
    public static class BentoLayout extends ViewGroup {
        private int cols = 6;
        private int rows = 3;
        private int gapPx = 12;

        public static class LayoutParams extends ViewGroup.LayoutParams {
            public int row, col, rowSpan, colSpan;

            public LayoutParams(int row, int col, int rowSpan, int colSpan) {
                super(MATCH_PARENT, MATCH_PARENT);
                this.row = row;
                this.col = col;
                this.rowSpan = Math.max(1, rowSpan);
                this.colSpan = Math.max(1, colSpan);
            }
        }

        public BentoLayout(Context ctx, int cols, int rows, int gapPx) {
            super(ctx);
            this.cols = Math.max(1, cols);
            this.rows = Math.max(1, rows);
            this.gapPx = gapPx;
        }

        @Override
        protected void onMeasure(int widthMeasureSpec, int heightMeasureSpec) {
            int w = MeasureSpec.getSize(widthMeasureSpec);
            int h = MeasureSpec.getSize(heightMeasureSpec);
            setMeasuredDimension(w, h);
            float cellW = (w - gapPx * (cols - 1)) / (float) cols;
            float cellH = (h - gapPx * (rows - 1)) / (float) rows;
            for (int i = 0; i < getChildCount(); i++) {
                View child = getChildAt(i);
                LayoutParams lp = (LayoutParams) child.getLayoutParams();
                int cw = Math.round(cellW * lp.colSpan + gapPx * (lp.colSpan - 1));
                int ch = Math.round(cellH * lp.rowSpan + gapPx * (lp.rowSpan - 1));
                child.measure(
                        MeasureSpec.makeMeasureSpec(Math.max(1, cw), MeasureSpec.EXACTLY),
                        MeasureSpec.makeMeasureSpec(Math.max(1, ch), MeasureSpec.EXACTLY));
            }
        }

        @Override
        protected void onLayout(boolean changed, int l, int t, int r, int b) {
            int w = r - l;
            int h = b - t;
            float cellW = (w - gapPx * (cols - 1)) / (float) cols;
            float cellH = (h - gapPx * (rows - 1)) / (float) rows;
            for (int i = 0; i < getChildCount(); i++) {
                View child = getChildAt(i);
                LayoutParams lp = (LayoutParams) child.getLayoutParams();
                int left = Math.round(lp.col * (cellW + gapPx));
                int top = Math.round(lp.row * (cellH + gapPx));
                int right = left + child.getMeasuredWidth();
                int bottom = top + child.getMeasuredHeight();
                child.layout(left, top, right, bottom);
            }
        }
    }

    /**
     * Crisp minimal white stroke vector icons matching the PC SVG icon library.
     */
    public static class VectorIconView extends View {
        private String iconName;
        private final Paint paint = new Paint(Paint.ANTI_ALIAS_FLAG);

        public VectorIconView(Context ctx, String iconName, int color) {
            super(ctx);
            this.iconName = iconName != null ? iconName : "sparkles";
            paint.setColor(color);
            paint.setStyle(Paint.Style.STROKE);
            paint.setStrokeCap(Paint.Cap.ROUND);
            paint.setStrokeJoin(Paint.Join.ROUND);
        }

        public void setIconName(String name) {
            if (name != null && !name.equals(this.iconName)) {
                this.iconName = name;
                invalidate();
            }
        }

        @Override
        protected void onDraw(Canvas c) {
            float w = getWidth();
            float h = getHeight();
            float s = Math.min(w, h);
            float ox = (w - s) * 0.5f;
            float oy = (h - s) * 0.5f;
            float u = s / 24f;
            paint.setStrokeWidth(Math.max(2f, u * 2.1f));

            c.save();
            c.translate(ox, oy);
            switch (iconName) {
                case "mic_off": {
                    c.drawLine(3 * u, 3 * u, 21 * u, 21 * u, paint);
                    c.drawRoundRect(new RectF(9 * u, 3 * u, 15 * u, 13 * u), 3 * u, 3 * u, paint);
                    c.drawArc(new RectF(5 * u, 6 * u, 19 * u, 17 * u), 15, 150, false, paint);
                    c.drawLine(12 * u, 17 * u, 12 * u, 21 * u, paint);
                    c.drawLine(9 * u, 21 * u, 15 * u, 21 * u, paint);
                    break;
                }
                case "radio": {
                    paint.setStyle(Paint.Style.FILL);
                    c.drawCircle(12 * u, 12 * u, 2.2f * u, paint);
                    paint.setStyle(Paint.Style.STROKE);
                    c.drawArc(new RectF(7 * u, 7 * u, 17 * u, 17 * u), -45, 90, false, paint);
                    c.drawArc(new RectF(7 * u, 7 * u, 17 * u, 17 * u), 135, 90, false, paint);
                    c.drawArc(new RectF(3.5f * u, 3.5f * u, 20.5f * u, 20.5f * u), -45, 90, false, paint);
                    c.drawArc(new RectF(3.5f * u, 3.5f * u, 20.5f * u, 20.5f * u), 135, 90, false, paint);
                    break;
                }
                case "clapperboard": {
                    c.drawRoundRect(new RectF(3 * u, 9 * u, 21 * u, 20 * u), 2 * u, 2 * u, paint);
                    c.drawLine(3 * u, 9 * u, 20 * u, 5 * u, paint);
                    c.drawLine(8 * u, 7.8f * u, 10 * u, 11.5f * u, paint);
                    c.drawLine(14 * u, 6.4f * u, 16 * u, 10.2f * u, paint);
                    break;
                }
                case "moon": {
                    Path p = new Path();
                    p.moveTo(15 * u, 4 * u);
                    p.cubicTo(8 * u, 5 * u, 6 * u, 13 * u, 11 * u, 18 * u);
                    p.cubicTo(14 * u, 21 * u, 19 * u, 20 * u, 20.5f * u, 16.5f * u);
                    p.cubicTo(15 * u, 17 * u, 11.5f * u, 12 * u, 15 * u, 4 * u);
                    c.drawPath(p, paint);
                    break;
                }
                case "volume": {
                    Path p = new Path();
                    p.moveTo(3 * u, 9 * u);
                    p.lineTo(7 * u, 9 * u);
                    p.lineTo(12 * u, 5 * u);
                    p.lineTo(12 * u, 19 * u);
                    p.lineTo(7 * u, 15 * u);
                    p.lineTo(3 * u, 15 * u);
                    p.close();
                    c.drawPath(p, paint);
                    c.drawArc(new RectF(12 * u, 8 * u, 17 * u, 16 * u), -50, 100, false, paint);
                    c.drawArc(new RectF(13 * u, 5 * u, 20.5f * u, 19 * u), -50, 100, false, paint);
                    break;
                }
                case "play": {
                    Path p = new Path();
                    p.moveTo(7 * u, 4 * u);
                    p.lineTo(19 * u, 12 * u);
                    p.lineTo(7 * u, 20 * u);
                    p.close();
                    c.drawPath(p, paint);
                    break;
                }
                case "play_solid": {
                    paint.setStyle(Paint.Style.FILL_AND_STROKE);
                    paint.setStrokeWidth(Math.max(2f, u * 1.6f));
                    Path p = new Path();
                    p.moveTo(8 * u, 5 * u);
                    p.lineTo(19 * u, 12 * u);
                    p.lineTo(8 * u, 19 * u);
                    p.close();
                    c.drawPath(p, paint);
                    paint.setStyle(Paint.Style.STROKE);
                    break;
                }
                case "pause": {
                    c.drawLine(8.5f * u, 5 * u, 8.5f * u, 19 * u, paint);
                    c.drawLine(15.5f * u, 5 * u, 15.5f * u, 19 * u, paint);
                    break;
                }
                case "pause_solid": {
                    paint.setStyle(Paint.Style.FILL);
                    c.drawRoundRect(new RectF(6.5f * u, 4.5f * u, 10.5f * u, 19.5f * u), 1.6f * u, 1.6f * u, paint);
                    c.drawRoundRect(new RectF(13.5f * u, 4.5f * u, 17.5f * u, 19.5f * u), 1.6f * u, 1.6f * u, paint);
                    paint.setStyle(Paint.Style.STROKE);
                    break;
                }
                case "prev_solid": {
                    paint.setStyle(Paint.Style.FILL);
                    c.drawRoundRect(new RectF(4.5f * u, 5.5f * u, 7.2f * u, 18.5f * u), 1.2f * u, 1.2f * u, paint);
                    paint.setStyle(Paint.Style.FILL_AND_STROKE);
                    paint.setStrokeWidth(Math.max(1.5f, u * 1.2f));
                    Path p = new Path();
                    p.moveTo(18.5f * u, 5.5f * u);
                    p.lineTo(9.2f * u, 12 * u);
                    p.lineTo(18.5f * u, 18.5f * u);
                    p.close();
                    c.drawPath(p, paint);
                    paint.setStyle(Paint.Style.STROKE);
                    break;
                }
                case "next_solid": {
                    paint.setStyle(Paint.Style.FILL);
                    c.drawRoundRect(new RectF(16.8f * u, 5.5f * u, 19.5f * u, 18.5f * u), 1.2f * u, 1.2f * u, paint);
                    paint.setStyle(Paint.Style.FILL_AND_STROKE);
                    paint.setStrokeWidth(Math.max(1.5f, u * 1.2f));
                    Path p = new Path();
                    p.moveTo(5.5f * u, 5.5f * u);
                    p.lineTo(14.8f * u, 12 * u);
                    p.lineTo(5.5f * u, 18.5f * u);
                    p.close();
                    c.drawPath(p, paint);
                    paint.setStyle(Paint.Style.STROKE);
                    break;
                }
                case "fold": {
                    c.drawLine(4 * u, 14 * u, 10 * u, 14 * u, paint);
                    c.drawLine(10 * u, 14 * u, 10 * u, 20 * u, paint);
                    c.drawLine(3.5f * u, 20.5f * u, 10 * u, 14 * u, paint);
                    c.drawLine(20 * u, 10 * u, 14 * u, 10 * u, paint);
                    c.drawLine(14 * u, 10 * u, 14 * u, 4 * u, paint);
                    c.drawLine(20.5f * u, 3.5f * u, 14 * u, 10 * u, paint);
                    break;
                }
                case "skip_prev": {
                    c.drawLine(6 * u, 5 * u, 6 * u, 19 * u, paint);
                    Path p = new Path();
                    p.moveTo(18 * u, 5 * u);
                    p.lineTo(9 * u, 12 * u);
                    p.lineTo(18 * u, 19 * u);
                    p.close();
                    c.drawPath(p, paint);
                    break;
                }
                case "skip_next": {
                    c.drawLine(18 * u, 5 * u, 18 * u, 19 * u, paint);
                    Path p = new Path();
                    p.moveTo(6 * u, 5 * u);
                    p.lineTo(15 * u, 12 * u);
                    p.lineTo(6 * u, 19 * u);
                    p.close();
                    c.drawPath(p, paint);
                    break;
                }
                case "monitor": {
                    c.drawRoundRect(new RectF(3 * u, 4 * u, 21 * u, 16 * u), 2 * u, 2 * u, paint);
                    c.drawLine(12 * u, 16 * u, 12 * u, 20 * u, paint);
                    c.drawLine(8 * u, 20 * u, 16 * u, 20 * u, paint);
                    break;
                }
                case "terminal": {
                    c.drawLine(4 * u, 7 * u, 10 * u, 12 * u, paint);
                    c.drawLine(10 * u, 12 * u, 4 * u, 17 * u, paint);
                    c.drawLine(12 * u, 18 * u, 20 * u, 18 * u, paint);
                    break;
                }
                case "sliders": {
                    c.drawLine(5 * u, 4 * u, 5 * u, 20 * u, paint);
                    c.drawLine(12 * u, 4 * u, 12 * u, 20 * u, paint);
                    c.drawLine(19 * u, 4 * u, 19 * u, 20 * u, paint);
                    c.drawLine(3 * u, 14 * u, 7 * u, 14 * u, paint);
                    c.drawLine(10 * u, 8 * u, 14 * u, 8 * u, paint);
                    c.drawLine(17 * u, 15 * u, 21 * u, 15 * u, paint);
                    break;
                }
                case "calculator": {
                    c.drawRoundRect(new RectF(5 * u, 3 * u, 19 * u, 21 * u), 2 * u, 2 * u, paint);
                    c.drawLine(8 * u, 7 * u, 16 * u, 7 * u, paint);
                    c.drawPoint(9 * u, 12 * u, paint);
                    c.drawPoint(12 * u, 12 * u, paint);
                    c.drawPoint(15 * u, 12 * u, paint);
                    c.drawPoint(9 * u, 16 * u, paint);
                    c.drawPoint(12 * u, 16 * u, paint);
                    c.drawPoint(15 * u, 16 * u, paint);
                    break;
                }
                case "globe": {
                    c.drawCircle(12 * u, 12 * u, 9 * u, paint);
                    c.drawLine(3 * u, 12 * u, 21 * u, 12 * u, paint);
                    c.drawOval(new RectF(8 * u, 3 * u, 16 * u, 21 * u), paint);
                    break;
                }
                case "lock": {
                    c.drawRoundRect(new RectF(4 * u, 11 * u, 20 * u, 21 * u), 2 * u, 2 * u, paint);
                    c.drawArc(new RectF(7.5f * u, 4 * u, 16.5f * u, 14 * u), 180, 180, false, paint);
                    break;
                }
                case "folder": {
                    Path p = new Path();
                    p.moveTo(3 * u, 6 * u);
                    p.lineTo(9.5f * u, 6 * u);
                    p.lineTo(11.5f * u, 8.5f * u);
                    p.lineTo(21 * u, 8.5f * u);
                    p.lineTo(21 * u, 19 * u);
                    p.lineTo(3 * u, 19 * u);
                    p.close();
                    c.drawPath(p, paint);
                    break;
                }
                case "timer": {
                    c.drawLine(9 * u, 3 * u, 15 * u, 3 * u, paint);
                    c.drawCircle(12 * u, 14 * u, 7.5f * u, paint);
                    c.drawLine(12 * u, 14 * u, 15.5f * u, 10.5f * u, paint);
                    break;
                }
                case "sun": {
                    c.drawCircle(12 * u, 12 * u, 4.5f * u, paint);
                    c.drawLine(12 * u, 2.5f * u, 12 * u, 5 * u, paint);
                    c.drawLine(12 * u, 19 * u, 12 * u, 21.5f * u, paint);
                    c.drawLine(2.5f * u, 12 * u, 5 * u, 12 * u, paint);
                    c.drawLine(19 * u, 12 * u, 21.5f * u, 12 * u, paint);
                    c.drawLine(5.5f * u, 5.5f * u, 7.2f * u, 7.2f * u, paint);
                    c.drawLine(16.8f * u, 16.8f * u, 18.5f * u, 18.5f * u, paint);
                    c.drawLine(18.5f * u, 5.5f * u, 16.8f * u, 7.2f * u, paint);
                    c.drawLine(7.2f * u, 16.8f * u, 5.5f * u, 18.5f * u, paint);
                    break;
                }
                case "cloud_sun":
                case "cloud": {
                    c.drawRoundRect(new RectF(4 * u, 11 * u, 20 * u, 19 * u), 4 * u, 4 * u, paint);
                    c.drawArc(new RectF(7 * u, 6 * u, 17 * u, 16 * u), 180, 180, false, paint);
                    break;
                }
                case "rain":
                case "snow":
                case "storm": {
                    c.drawRoundRect(new RectF(4 * u, 7 * u, 20 * u, 14.5f * u), 3.8f * u, 3.8f * u, paint);
                    c.drawLine(8 * u, 17 * u, 7 * u, 20.5f * u, paint);
                    c.drawLine(12.5f * u, 17 * u, 11.5f * u, 20.5f * u, paint);
                    c.drawLine(17 * u, 17 * u, 16 * u, 20.5f * u, paint);
                    break;
                }
                default: {
                    // Sparkles / generic
                    Path p = new Path();
                    p.moveTo(12 * u, 3 * u);
                    p.lineTo(14.5f * u, 9.5f * u);
                    p.lineTo(21 * u, 12 * u);
                    p.lineTo(14.5f * u, 14.5f * u);
                    p.lineTo(12 * u, 21 * u);
                    p.lineTo(9.5f * u, 14.5f * u);
                    p.lineTo(3 * u, 12 * u);
                    p.lineTo(9.5f * u, 9.5f * u);
                    p.close();
                    c.drawPath(p, paint);
                    break;
                }
            }
            c.restore();
        }
    }

    /**
     * Smooth green/cyan sparkline area chart like BoardUI & reference screenshot.
     */
    public static class SparklineView extends View {
        private int[] values = new int[]{20, 25, 22, 30, 28, 35, 32, 38};
        private final int accentColor;
        private final Paint linePaint = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Paint fillPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Path linePath = new Path();
        private final Path areaPath = new Path();

        public SparklineView(Context ctx, int accentColor) {
            super(ctx);
            this.accentColor = accentColor;
            linePaint.setColor(accentColor);
            linePaint.setStyle(Paint.Style.STROKE);
            linePaint.setStrokeWidth(3.5f);
            linePaint.setStrokeCap(Paint.Cap.ROUND);
            linePaint.setStrokeJoin(Paint.Join.ROUND);
            fillPaint.setStyle(Paint.Style.FILL);
        }

        public void setValues(int[] data) {
            if (data != null && data.length >= 2) {
                this.values = data;
                invalidate();
            }
        }

        @Override
        protected void onDraw(Canvas c) {
            int w = getWidth();
            int h = getHeight();
            if (w <= 0 || h <= 0 || values.length < 2) return;

            linePath.reset();
            areaPath.reset();
            float stepX = w / (float) (values.length - 1);
            for (int i = 0; i < values.length; i++) {
                float x = i * stepX;
                float clamped = Math.max(2, Math.min(100, values[i]));
                float y = h - 4 - (clamped / 100f) * (h - 10);
                if (i == 0) {
                    linePath.moveTo(x, y);
                    areaPath.moveTo(x, h);
                    areaPath.lineTo(x, y);
                } else {
                    linePath.lineTo(x, y);
                    areaPath.lineTo(x, y);
                }
            }
            areaPath.lineTo(w, h);
            areaPath.close();

            int topColor = Color.argb(110, Color.red(accentColor), Color.green(accentColor), Color.blue(accentColor));
            int botColor = Color.argb(8, Color.red(accentColor), Color.green(accentColor), Color.blue(accentColor));
            fillPaint.setShader(new LinearGradient(0, 0, 0, h, topColor, botColor, Shader.TileMode.CLAMP));

            c.drawPath(areaPath, fillPaint);
            c.drawPath(linePath, linePaint);
        }
    }

    /**
     * Vertical interactive volume slider matching the reference screenshot.
     */
    public static class VerticalSliderView extends View {
        public interface OnVolumeChange {
            void onChanging(int value);
            void onCommit(int value);
        }

        private int value = 50;
        private boolean dragging = false;
        private final boolean horizontal;
        private final int barCount;
        private final float[] wakes;
        private float pointerRatio = 0.5f;
        private float lastRatio = 0.5f;
        private int lastHapticBar = -1;
        private final OnVolumeChange listener;
        private final Paint inactivePaint = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Paint activePaint = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Paint headPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final RectF barRect = new RectF();

        public VerticalSliderView(Context ctx, int accentColor, OnVolumeChange listener) {
            this(ctx, accentColor, false, listener);
        }

        public VerticalSliderView(Context ctx, int accentColor, boolean horizontal, OnVolumeChange listener) {
            super(ctx);
            this.horizontal = horizontal;
            this.barCount = horizontal ? 25 : 19;
            this.wakes = new float[this.barCount];
            this.listener = listener;
            inactivePaint.setColor(Color.parseColor("#2E2E36"));
            activePaint.setColor(accentColor);
            headPaint.setColor(Color.WHITE);
        }

        public void setValueFromServer(int v) {
            if (!dragging) {
                this.value = Math.max(0, Math.min(100, v));
                this.pointerRatio = this.value / 100f;
                invalidate();
            }
        }

        private void exciteWake(float ratio) {
            float vel = Math.min(1f, Math.abs(ratio - lastRatio) * 16f);
            float headPos = ratio * (barCount - 1);
            float spread = 3.0f + vel * 3.8f;
            for (int i = 0; i < barCount; i++) {
                float d = Math.abs(i - headPos);
                if (d < 4.5f) {
                    float boost = (float) Math.exp(-(d * d) / spread);
                    if (boost > wakes[i]) wakes[i] = boost;
                }
            }
            lastRatio = ratio;
            pointerRatio = ratio;
        }

        @Override
        public boolean onTouchEvent(MotionEvent ev) {
            getParent().requestDisallowInterceptTouchEvent(true);
            int action = ev.getActionMasked();
            float ratio;
            if (horizontal) {
                float w = getWidth();
                float pad = 12f;
                float usable = Math.max(1f, w - pad * 2f);
                ratio = Math.max(0f, Math.min(1f, (ev.getX() - pad) / usable));
            } else {
                float h = getHeight();
                float pad = 12f;
                float usable = Math.max(1f, h - pad * 2f);
                ratio = Math.max(0f, Math.min(1f, 1f - ((ev.getY() - pad) / usable)));
            }
            int nextVal = Math.round(ratio * 100f);
            int barIdx = Math.round(ratio * (barCount - 1));

            if (action == MotionEvent.ACTION_DOWN) {
                dragging = true;
                lastRatio = ratio;
                exciteWake(ratio);
                value = nextVal;
                lastHapticBar = barIdx;
                performHapticFeedback(android.view.HapticFeedbackConstants.CLOCK_TICK);
                postInvalidateOnAnimation();
                if (listener != null) listener.onChanging(value);
                return true;
            } else if (action == MotionEvent.ACTION_MOVE) {
                exciteWake(ratio);
                if (barIdx != lastHapticBar) {
                    lastHapticBar = barIdx;
                    performHapticFeedback(android.view.HapticFeedbackConstants.CLOCK_TICK);
                }
                if (nextVal != value) {
                    value = nextVal;
                    if (listener != null) listener.onChanging(value);
                }
                postInvalidateOnAnimation();
                return true;
            } else if (action == MotionEvent.ACTION_UP || action == MotionEvent.ACTION_CANCEL) {
                dragging = false;
                value = nextVal;
                postInvalidateOnAnimation();
                if (listener != null) listener.onCommit(value);
                return true;
            }
            return super.onTouchEvent(ev);
        }

        @Override
        protected void onDraw(Canvas c) {
            float w = getWidth();
            float h = getHeight();
            if (w <= 4f || h <= 4f) return;

            int activeIdx = Math.round((value / 100f) * (barCount - 1));
            float headPos = pointerRatio * (barCount - 1);
            boolean keepAnimating = dragging;

            for (int i = 0; i < barCount; i++) {
                float target = 0f;
                if (dragging) {
                    float d = Math.abs(i - headPos);
                    if (d < 4.2f) target = (float) Math.exp(-(d * d) / 4.2f);
                }
                wakes[i] += (target - wakes[i]) * (dragging ? 0.34f : 0.16f);
                if (wakes[i] < 0.008f) wakes[i] = 0f;
                else keepAnimating = true;
            }

            if (horizontal) {
                float padX = Math.max(8f, w * 0.03f);
                float usableW = Math.max(1f, w - padX * 2f);
                float step = usableW / Math.max(1, barCount - 1);
                float barW = Math.max(2.6f, Math.min(4.8f, step * 0.42f));
                float baseH = h * 0.44f;
                float boostH = h * 0.44f;
                float cy = h * 0.5f;
                for (int i = 0; i < barCount; i++) {
                    float bx = padX + i * step;
                    float bh = Math.min(h - 4f, baseH + wakes[i] * boostH);
                    float rad = barW * 0.5f;
                    barRect.set(bx - rad, cy - bh * 0.5f, bx + rad, cy + bh * 0.5f);
                    Paint p = (value > 0 && i == activeIdx) ? headPaint : (value > 0 && i <= activeIdx ? activePaint : inactivePaint);
                    c.drawRoundRect(barRect, rad, rad, p);
                }
            } else {
                float padY = Math.max(8f, h * 0.04f);
                float usableH = Math.max(1f, h - padY * 2f);
                float step = usableH / Math.max(1, barCount - 1);
                float barH = Math.max(2.6f, Math.min(4.8f, step * 0.44f));
                float baseW = w * 0.46f;
                float boostW = w * 0.44f;
                float cx = w * 0.5f;
                for (int i = 0; i < barCount; i++) {
                    float by = (h - padY) - i * step;
                    float bw = Math.min(w - 6f, baseW + wakes[i] * boostW);
                    float rad = barH * 0.5f;
                    barRect.set(cx - bw * 0.5f, by - rad, cx + bw * 0.5f, by + rad);
                    Paint p = (value > 0 && i == activeIdx) ? headPaint : (value > 0 && i <= activeIdx ? activePaint : inactivePaint);
                    c.drawRoundRect(barRect, rad, rad, p);
                }
            }

            if (keepAnimating) {
                postInvalidateOnAnimation();
            }
        }
    }

    /**
     * Multi-color gradient pill progress bar (green -> lime -> amber) like the reference card.
     */
    public static class GradientBarView extends View {
        private float percent = 40f;
        private final Paint bgPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Paint fgPaint = new Paint(Paint.ANTI_ALIAS_FLAG);

        public GradientBarView(Context ctx) {
            super(ctx);
            bgPaint.setColor(Color.parseColor("#2A2A32"));
        }

        public void setPercent(double pct) {
            this.percent = (float) Math.max(4.0, Math.min(100.0, pct));
            invalidate();
        }

        @Override
        protected void onDraw(Canvas c) {
            float w = getWidth();
            float h = getHeight();
            float r = h * 0.5f;
            c.drawRoundRect(new RectF(0, 0, w, h), r, r, bgPaint);
            float fw = w * (percent / 100f);
            fgPaint.setShader(new LinearGradient(
                    0, 0, w, 0,
                    new int[]{Color.parseColor("#22C55E"), Color.parseColor("#A3E635"), Color.parseColor("#F59E0B")},
                    null, Shader.TileMode.CLAMP));
            c.drawRoundRect(new RectF(0, 0, fw, h), r, r, fgPaint);
        }
    }

    /**
     * Synthwave sunset + perspective grid backdrop for the large Media Card.
     */
    public static class MediaCoverView extends View {
        private final Paint bgPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Paint sunPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Paint gridPaint = new Paint(Paint.ANTI_ALIAS_FLAG);

        public MediaCoverView(Context ctx) {
            super(ctx);
            gridPaint.setColor(Color.argb(75, 56, 189, 248));
            gridPaint.setStrokeWidth(1.5f);
        }

        @Override
        protected void onDraw(Canvas c) {
            float w = getWidth();
            float h = getHeight();
            if (w <= 0 || h <= 0) return;

            bgPaint.setShader(new LinearGradient(
                    0, 0, 0, h,
                    new int[]{Color.parseColor("#1E1148"), Color.parseColor("#6D28D9"), Color.parseColor("#151128")},
                    new float[]{0f, 0.56f, 1f}, Shader.TileMode.CLAMP));
            c.drawRect(0, 0, w, h, bgPaint);

            float sunR = Math.min(w, h) * 0.27f;
            float sunX = w * 0.5f;
            float sunY = h * 0.44f;
            sunPaint.setShader(new RadialGradient(
                    sunX, sunY - sunR * 0.3f, sunR * 1.3f,
                    Color.parseColor("#FDE047"), Color.parseColor("#F97316"), Shader.TileMode.CLAMP));
            c.drawCircle(sunX, sunY, sunR, sunPaint);

            // Horizon & perspective grid
            float horizon = h * 0.58f;
            c.drawLine(0, horizon, w, horizon, gridPaint);
            for (int i = 1; i <= 5; i++) {
                float y = horizon + (h - horizon) * (i * i / 25f);
                c.drawLine(0, y, w, y, gridPaint);
            }
            for (int i = -4; i <= 4; i++) {
                float topX = sunX + i * (w * 0.08f);
                float botX = sunX + i * (w * 0.26f);
                c.drawLine(topX, horizon, botX, h, gridPaint);
            }
        }
    }

    /**
     * Bencho-inspired Vinyl Sleeve view: rounded album sleeve on the left,
     * spinning vinyl disc slides out smoothly while playing and tucks in on pause.
     */
    public static class VinylSleeveView extends View {
        private Bitmap bitmap;
        private final float radiusPx;
        private boolean playing = false;
        private float slideProgress = 0f; // 0 = tucked in, 1 = slid out
        private float angleDeg = 0f;

        private final Paint bmpPaint = new Paint(Paint.ANTI_ALIAS_FLAG | Paint.FILTER_BITMAP_FLAG);
        private final Paint fallbackPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Paint discPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Paint groovePaint = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Paint labelPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Paint holePaint = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Paint borderPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Path clipPath = new Path();

        public VinylSleeveView(Context ctx, float radiusPx) {
            super(ctx);
            this.radiusPx = radiusPx;
            discPaint.setColor(Color.parseColor("#111114"));
            groovePaint.setColor(Color.parseColor("#2A2A32"));
            groovePaint.setStyle(Paint.Style.STROKE);
            groovePaint.setStrokeWidth(1.4f);
            labelPaint.setColor(Color.parseColor("#E11D48"));
            holePaint.setColor(Color.parseColor("#09090B"));
            borderPaint.setColor(Color.parseColor("#33FFFFFF"));
            borderPaint.setStyle(Paint.Style.STROKE);
            borderPaint.setStrokeWidth(1.5f);
        }

        public void setBitmap(Bitmap bmp) {
            this.bitmap = bmp;
            invalidate();
        }

        public void setPlaying(boolean isPlaying) {
            if (this.playing != isPlaying) {
                this.playing = isPlaying;
                postInvalidateOnAnimation();
            }
        }

        @Override
        protected void onDraw(Canvas c) {
            int w = getWidth();
            int h = getHeight();
            if (w <= 0 || h <= 0) return;

            float targetSlide = playing ? 1f : 0f;
            boolean animating = false;
            if (Math.abs(slideProgress - targetSlide) > 0.01f) {
                slideProgress += (targetSlide - slideProgress) * 0.16f;
                animating = true;
            } else {
                slideProgress = targetSlide;
            }
            if (playing) {
                angleDeg = (angleDeg + 1.8f) % 360f;
                animating = true;
            }

            // Sleeve square size = height; extra width on the right reveals spinning vinyl
            float sleeveSize = Math.min(h, w * 0.80f);
            float discR = sleeveSize * 0.45f;
            float discCx = sleeveSize * 0.55f + slideProgress * (w - sleeveSize * 0.55f - discR - 2f);
            float discCy = h * 0.5f;

            // 1. Draw spinning vinyl disc peeking out from the sleeve
            if (slideProgress > 0.02f) {
                c.save();
                c.rotate(angleDeg, discCx, discCy);
                c.drawCircle(discCx, discCy, discR, discPaint);
                c.drawCircle(discCx, discCy, discR * 0.84f, groovePaint);
                c.drawCircle(discCx, discCy, discR * 0.68f, groovePaint);
                c.drawCircle(discCx, discCy, discR * 0.52f, groovePaint);
                c.drawCircle(discCx, discCy, discR * 0.30f, labelPaint);
                c.drawCircle(discCx, discCy, discR * 0.09f, holePaint);
                c.restore();
            }

            // 2. Draw rounded album art sleeve on top
            float top = (h - sleeveSize) * 0.5f;
            RectF sleeveRect = new RectF(0, top, sleeveSize, top + sleeveSize);
            clipPath.reset();
            clipPath.addRoundRect(sleeveRect, radiusPx, radiusPx, Path.Direction.CW);
            c.save();
            c.clipPath(clipPath);
            if (bitmap != null && !bitmap.isRecycled()) {
                c.drawBitmap(bitmap, new Rect(0, 0, bitmap.getWidth(), bitmap.getHeight()), sleeveRect, bmpPaint);
            } else {
                fallbackPaint.setShader(new LinearGradient(
                        0, top, sleeveSize, top + sleeveSize,
                        Color.parseColor("#F97316"), Color.parseColor("#7C3AED"), Shader.TileMode.CLAMP));
                c.drawRect(sleeveRect, fallbackPaint);
            }
            c.restore();
            c.drawRoundRect(sleeveRect, radiusPx, radiusPx, borderPaint);

            if (animating) {
                postInvalidateOnAnimation();
            }
        }
    }

    /**
     * Bencho-inspired 4-bar live audio equalizer animation.
     */
    public static class EqualizerBarsView extends View {
        private boolean playing = false;
        private float phase = 0f;
        private final Paint barPaint = new Paint(Paint.ANTI_ALIAS_FLAG);

        public EqualizerBarsView(Context ctx, int color) {
            super(ctx);
            barPaint.setColor(color);
        }

        public void setPlaying(boolean isPlaying) {
            if (this.playing != isPlaying) {
                this.playing = isPlaying;
                postInvalidateOnAnimation();
            }
        }

        @Override
        protected void onDraw(Canvas c) {
            float w = getWidth();
            float h = getHeight();
            if (w <= 0 || h <= 0) return;

            int bars = 4;
            float gap = w * 0.14f;
            float bw = (w - gap * (bars - 1)) / bars;
            float r = bw * 0.5f;

            for (int i = 0; i < bars; i++) {
                float ratio;
                if (playing) {
                    double wave = Math.sin(phase + i * 1.35) * 0.5 + 0.5;
                    ratio = 0.25f + (float) wave * 0.72f;
                } else {
                    ratio = 0.22f;
                }
                float bh = Math.max(bw, h * ratio);
                float left = i * (bw + gap);
                c.drawRoundRect(new RectF(left, h - bh, left + bw, h), r, r, barPaint);
            }

            if (playing) {
                phase += 0.16f;
                postInvalidateDelayed(33);
            }
        }
    }

    /**
     * Bencho-inspired morphing Play/Pause hero button:
     * - Smoothly morphs between squircle (paused) and full circle (playing)
     * - Subtle breathing glow halo while playing
     * - Optical-centered crisp glyphs with generous breathing padding
     */
    public static class MorphPlayButton extends View {
        private boolean playing = false;
        private float morph = 0f; // 0 = paused (squircle + play), 1 = playing (circle + pause)
        private float pulsePhase = 0f;

        private final Paint haloPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Paint bgPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Paint iconPaint = new Paint(Paint.ANTI_ALIAS_FLAG);

        public MorphPlayButton(Context ctx) {
            super(ctx);
            bgPaint.setColor(Color.WHITE);
            iconPaint.setColor(Color.parseColor("#09090B"));
            iconPaint.setStyle(Paint.Style.FILL_AND_STROKE);
            iconPaint.setStrokeCap(Paint.Cap.ROUND);
            iconPaint.setStrokeJoin(Paint.Join.ROUND);
        }

        public void setPlaying(boolean isPlaying) {
            if (this.playing != isPlaying) {
                this.playing = isPlaying;
                postInvalidateOnAnimation();
            }
        }

        @Override
        protected void onDraw(Canvas c) {
            float w = getWidth();
            float h = getHeight();
            if (w <= 0 || h <= 0) return;

            float target = playing ? 1f : 0f;
            boolean animating = false;
            if (Math.abs(morph - target) > 0.01f) {
                morph += (target - morph) * 0.22f;
                animating = true;
            } else {
                morph = target;
            }

            float cx = w * 0.5f;
            float cy = h * 0.5f;
            float baseSize = Math.min(w, h) * 0.80f;
            float half = baseSize * 0.5f;

            // Soft breathing glow ring when playing
            if (playing || morph > 0.1f) {
                float pulse = (float) (Math.sin(pulsePhase) * 0.5 + 0.5);
                int alpha = Math.round(morph * (22 + pulse * 30));
                haloPaint.setColor(Color.argb(alpha, 255, 255, 255));
                float haloR = half + (Math.min(w, h) * 0.09f) * (0.4f + pulse * 0.6f);
                c.drawCircle(cx, cy, haloR, haloPaint);
                if (playing) {
                    pulsePhase += 0.09f;
                    animating = true;
                }
            }

            // Morphing container: squircle (0.32*size) -> circle (0.50*size)
            float cornerR = baseSize * (0.31f + 0.19f * morph);
            c.drawRoundRect(new RectF(cx - half, cy - half, cx + half, cy + half), cornerR, cornerR, bgPaint);

            // Crisp generously-padded inner glyph (44% of button diameter)
            float g = baseSize * 0.42f;
            iconPaint.setStrokeWidth(Math.max(1.8f, g * 0.14f));

            // Play triangle (fades & rotates out as morph -> 1)
            if (morph < 0.98f) {
                c.save();
                float s = 1f - morph * 0.35f;
                c.translate(cx + g * 0.06f, cy); // optical center shift
                c.rotate(morph * 35f);
                c.scale(s, s);
                iconPaint.setAlpha(Math.round((1f - morph) * 255));
                Path p = new Path();
                p.moveTo(-g * 0.36f, -g * 0.44f);
                p.lineTo(g * 0.44f, 0f);
                p.lineTo(-g * 0.36f, g * 0.44f);
                p.close();
                c.drawPath(p, iconPaint);
                c.restore();
            }

            // Pause rounded bars (fades & scales in as morph -> 1)
            if (morph > 0.02f) {
                c.save();
                float s = 0.65f + morph * 0.35f;
                c.translate(cx, cy);
                c.rotate((1f - morph) * -35f);
                c.scale(s, s);
                iconPaint.setAlpha(Math.round(morph * 255));
                iconPaint.setStyle(Paint.Style.FILL);
                float barW = g * 0.25f;
                float barH = g * 0.86f;
                float gap = g * 0.22f;
                float r = barW * 0.48f;
                c.drawRoundRect(new RectF(-gap * 0.5f - barW, -barH * 0.5f, -gap * 0.5f, barH * 0.5f), r, r, iconPaint);
                c.drawRoundRect(new RectF(gap * 0.5f, -barH * 0.5f, gap * 0.5f + barW, barH * 0.5f), r, r, iconPaint);
                iconPaint.setStyle(Paint.Style.FILL_AND_STROKE);
                c.restore();
            }
            iconPaint.setAlpha(255);

            if (animating) {
                postInvalidateDelayed(25);
            }
        }
    }

    /**
     * Tactile media icon button with generous breathing margin, ripple glow & directional kick.
     */
    public static class TactileMediaButton extends View {
        private final String iconName;
        private final int iconColor;
        private float ripple = 0f;
        private final Paint ripplePaint = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Paint paint = new Paint(Paint.ANTI_ALIAS_FLAG);

        public TactileMediaButton(Context ctx, String iconName, int iconColor) {
            super(ctx);
            this.iconName = iconName;
            this.iconColor = iconColor;
            paint.setColor(iconColor);
            paint.setStrokeCap(Paint.Cap.ROUND);
            paint.setStrokeJoin(Paint.Join.ROUND);
        }

        public void triggerRipple() {
            ripple = 1f;
            postInvalidateOnAnimation();
        }

        @Override
        protected void onDraw(Canvas c) {
            float w = getWidth();
            float h = getHeight();
            if (w <= 0 || h <= 0) return;

            if (ripple > 0.02f) {
                ripplePaint.setColor(Color.argb(Math.round(ripple * 55), 255, 255, 255));
                float r = (Math.min(w, h) * 0.46f) * (1.08f - ripple * 0.25f);
                c.drawCircle(w * 0.5f, h * 0.5f, r, ripplePaint);
                ripple *= 0.84f;
                postInvalidateDelayed(20);
            } else {
                ripple = 0f;
            }

            // Keep glyph at 52% of button box for generous Bencho breathing room
            float s = Math.min(w, h) * 0.52f;
            float ox = (w - s) * 0.5f;
            float oy = (h - s) * 0.5f;
            float u = s / 24f;

            c.save();
            c.translate(ox, oy);
            paint.setColor(iconColor);
            if ("prev".equals(iconName)) {
                paint.setStyle(Paint.Style.FILL);
                c.drawRoundRect(new RectF(4f * u, 5.5f * u, 6.8f * u, 18.5f * u), 1.4f * u, 1.4f * u, paint);
                paint.setStyle(Paint.Style.FILL_AND_STROKE);
                paint.setStrokeWidth(Math.max(1.5f, u * 1.4f));
                Path p = new Path();
                p.moveTo(19f * u, 5.8f * u);
                p.lineTo(9.4f * u, 12f * u);
                p.lineTo(19f * u, 18.2f * u);
                p.close();
                c.drawPath(p, paint);
            } else if ("next".equals(iconName)) {
                paint.setStyle(Paint.Style.FILL);
                c.drawRoundRect(new RectF(17.2f * u, 5.5f * u, 20f * u, 18.5f * u), 1.4f * u, 1.4f * u, paint);
                paint.setStyle(Paint.Style.FILL_AND_STROKE);
                paint.setStrokeWidth(Math.max(1.5f, u * 1.4f));
                Path p = new Path();
                p.moveTo(5f * u, 5.8f * u);
                p.lineTo(14.6f * u, 12f * u);
                p.lineTo(5f * u, 18.2f * u);
                p.close();
                c.drawPath(p, paint);
            } else if ("seek_back".equals(iconName)) {
                paint.setStyle(Paint.Style.FILL_AND_STROKE);
                paint.setStrokeWidth(Math.max(1.2f, u * 1.2f));
                Path p1 = new Path();
                p1.moveTo(11.5f * u, 5.5f * u);
                p1.lineTo(3f * u, 12f * u);
                p1.lineTo(11.5f * u, 18.5f * u);
                p1.close();
                c.drawPath(p1, paint);
                Path p2 = new Path();
                p2.moveTo(21f * u, 5.5f * u);
                p2.lineTo(12.5f * u, 12f * u);
                p2.lineTo(21f * u, 18.5f * u);
                p2.close();
                c.drawPath(p2, paint);
            } else if ("seek_fwd".equals(iconName)) {
                paint.setStyle(Paint.Style.FILL_AND_STROKE);
                paint.setStrokeWidth(Math.max(1.2f, u * 1.2f));
                Path p1 = new Path();
                p1.moveTo(3f * u, 5.5f * u);
                p1.lineTo(11.5f * u, 12f * u);
                p1.lineTo(3f * u, 18.5f * u);
                p1.close();
                c.drawPath(p1, paint);
                Path p2 = new Path();
                p2.moveTo(12.5f * u, 5.5f * u);
                p2.lineTo(21f * u, 12f * u);
                p2.lineTo(12.5f * u, 18.5f * u);
                p2.close();
                c.drawPath(p2, paint);
            } else if ("fullscreen".equals(iconName)) {
                paint.setStyle(Paint.Style.STROKE);
                paint.setStrokeWidth(Math.max(2f, u * 2.2f));
                c.drawLine(14f * u, 4f * u, 20f * u, 4f * u, paint);
                c.drawLine(20f * u, 4f * u, 20f * u, 10f * u, paint);
                c.drawLine(20f * u, 4f * u, 13.5f * u, 10.5f * u, paint);
                c.drawLine(10f * u, 20f * u, 4f * u, 20f * u, paint);
                c.drawLine(4f * u, 20f * u, 4f * u, 14f * u, paint);
                c.drawLine(4f * u, 20f * u, 10.5f * u, 13.5f * u, paint);
            } else if ("mute".equals(iconName)) {
                paint.setStyle(Paint.Style.STROKE);
                paint.setStrokeWidth(Math.max(2f, u * 2.2f));
                c.drawLine(3.5f * u, 3.5f * u, 20.5f * u, 20.5f * u, paint);
                c.drawRoundRect(new RectF(9 * u, 3.5f * u, 15 * u, 12.5f * u), 3 * u, 3 * u, paint);
                c.drawArc(new RectF(5.5f * u, 6.5f * u, 18.5f * u, 16.5f * u), 18, 144, false, paint);
                c.drawLine(12 * u, 16.5f * u, 12 * u, 20.5f * u, paint);
            }
            c.restore();
        }
    }

    /**
     * Fullscreen center-cropped album poster backdrop with dark cinematic scrim for legible lyrics.
     */
    public static class PosterBackdropView extends View {
        private Bitmap bitmap;
        private int tintColor = Color.parseColor("#3B3044");
        private final Paint bmpPaint = new Paint(Paint.ANTI_ALIAS_FLAG | Paint.FILTER_BITMAP_FLAG);
        private final Paint fallbackPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Paint scrimPaint = new Paint(Paint.ANTI_ALIAS_FLAG);

        public PosterBackdropView(Context ctx) {
            super(ctx);
        }

        public void setPoster(Bitmap bmp, int tintColor) {
            this.bitmap = bmp;
            this.tintColor = tintColor;
            invalidate();
        }

        @Override
        protected void onDraw(Canvas c) {
            int w = getWidth();
            int h = getHeight();
            if (w <= 0 || h <= 0) return;

            if (bitmap != null && !bitmap.isRecycled()) {
                int bw = bitmap.getWidth();
                int bh = bitmap.getHeight();
                float scale = Math.max(w / (float) bw, h / (float) bh);
                float sw = bw * scale;
                float sh = bh * scale;
                float left = (w - sw) * 0.5f;
                float top = (h - sh) * 0.5f;
                c.drawBitmap(bitmap, new Rect(0, 0, bw, bh), new RectF(left, top, left + sw, top + sh), bmpPaint);
            } else {
                fallbackPaint.setShader(new LinearGradient(
                        0, 0, w, h,
                        tintColor, Color.parseColor("#0B0B0F"), Shader.TileMode.CLAMP));
                c.drawRect(0, 0, w, h, fallbackPaint);
            }

            // Cinematic dark vignette scrim so centered lyrics stay crisp over bright album art
            scrimPaint.setShader(new LinearGradient(
                    0, 0, 0, h,
                    new int[]{Color.argb(135, 9, 9, 12), Color.argb(150, 9, 9, 12), Color.argb(205, 9, 9, 12)},
                    new float[]{0f, 0.52f, 1f}, Shader.TileMode.CLAMP));
            c.drawRect(0, 0, w, h, scrimPaint);
        }
    }

    /** Rounded 16:9 widescreen thumbnail view for Cinema Video Remote mode. */
    public static class RoundedThumbView extends View {
        private Bitmap bitmap;
        private final float radiusPx;
        private final Paint bmpPaint = new Paint(Paint.ANTI_ALIAS_FLAG | Paint.FILTER_BITMAP_FLAG);
        private final Paint fallbackPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Paint borderPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Path clipPath = new Path();

        public RoundedThumbView(Context ctx, float radiusPx) {
            super(ctx);
            this.radiusPx = radiusPx;
            borderPaint.setColor(Color.parseColor("#38FFFFFF"));
            borderPaint.setStyle(Paint.Style.STROKE);
            borderPaint.setStrokeWidth(1.6f);
        }

        public void setBitmap(Bitmap bmp) {
            this.bitmap = bmp;
            invalidate();
        }

        @Override
        protected void onDraw(Canvas c) {
            int w = getWidth();
            int h = getHeight();
            if (w <= 0 || h <= 0) return;
            RectF rect = new RectF(0, 0, w, h);
            clipPath.reset();
            clipPath.addRoundRect(rect, radiusPx, radiusPx, Path.Direction.CW);
            c.save();
            c.clipPath(clipPath);
            if (bitmap != null && !bitmap.isRecycled()) {
                int bw = bitmap.getWidth();
                int bh = bitmap.getHeight();
                float scale = Math.max(w / (float) bw, h / (float) bh);
                float sw = bw * scale;
                float sh = bh * scale;
                float left = (w - sw) * 0.5f;
                float top = (h - sh) * 0.5f;
                c.drawBitmap(bitmap, new Rect(0, 0, bw, bh), new RectF(left, top, left + sw, top + sh), bmpPaint);
            } else {
                fallbackPaint.setShader(new LinearGradient(
                        0, 0, w, h,
                        Color.parseColor("#2563EB"), Color.parseColor("#7C3AED"), Shader.TileMode.CLAMP));
                c.drawRect(rect, fallbackPaint);
            }
            c.restore();
            c.drawRoundRect(new RectF(1f, 1f, w - 1f, h - 1f), radiusPx, radiusPx, borderPaint);
        }
    }

    /**
     * From Uiverse.io by Vosoone - https://uiverse.io/Vosoone/afraid-fish-87
     * MIT License, Copyright (c) Vosoone (Vosoone)
     * Native Android Canvas port: sunset sky gradient, pulsing glowing square sun,
     * two-layer geometric hills landscape, and subtle CRT scanlines.
     */
    public static class WeatherBackdropView extends View {
        private String weatherIcon = "sun";
        private final float radiusPx;
        private float phase = 0f;
        private final Paint skyPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Paint glowPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Paint sunPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Paint hillPaint = new Paint();
        private final Paint scanPaint = new Paint();
        private final Paint rimPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Path clipPath = new Path();
        private final Path hill1 = new Path();
        private final Path hill2 = new Path();

        public WeatherBackdropView(Context ctx, float radiusPx) {
            super(ctx);
            this.radiusPx = radiusPx;
            hillPaint.setAntiAlias(false);
            hillPaint.setStyle(Paint.Style.FILL);
            sunPaint.setColor(Color.WHITE);
            scanPaint.setColor(Color.argb(13, 0, 0, 0));
            rimPaint.setStyle(Paint.Style.STROKE);
            rimPaint.setStrokeWidth(1.5f);
            rimPaint.setColor(Color.parseColor("#38FFFFFF"));
        }

        public void setWeatherIcon(String icon) {
            if (icon != null && !icon.isEmpty() && !icon.equals(this.weatherIcon)) {
                this.weatherIcon = icon;
                invalidate();
            }
        }

        @Override
        protected void onDraw(Canvas c) {
            int w = getWidth();
            int h = getHeight();
            if (w <= 0 || h <= 0) return;

            phase += 0.055f;
            float pulse = 0.5f + 0.5f * (float) Math.sin(phase);

            RectF rect = new RectF(0, 0, w, h);
            clipPath.reset();
            clipPath.addRoundRect(rect, radiusPx, radiusPx, Path.Direction.CW);
            c.save();
            c.clipPath(clipPath);

            // 1. Sky gradient (default Vosoone sunny amber #FFB347 -> #FF8C42)
            int cTop = 0xFFFFB347, cBot = 0xFFFF8C42;
            int hBack = 0xFF4D6D3D, hFront = 0xFF6A994E;
            if ("cloud".equals(weatherIcon)) {
                cTop = 0xFF748CAB; cBot = 0xFF3E5C76;
            } else if ("rain".equals(weatherIcon)) {
                cTop = 0xFF3A6073; cBot = 0xFF16222A;
                hBack = 0xFF264653; hFront = 0xFF2A9D8F;
            } else if ("snow".equals(weatherIcon)) {
                cTop = 0xFF8ECAE6; cBot = 0xFF457B9D;
                hBack = 0xFF64748B; hFront = 0xFF94A3B8;
            } else if ("storm".equals(weatherIcon)) {
                cTop = 0xFF4A4E69; cBot = 0xFF22223B;
                hBack = 0xFF264653; hFront = 0xFF2A9D8F;
            }

            skyPaint.setShader(new LinearGradient(0, 0, 0, h, cTop, cBot, Shader.TileMode.CLAMP));
            c.drawRect(rect, skyPaint);

            // 2. Top-right pulsing glow + glowing white square pixel sun
            float sunSz = Math.max(22f, Math.min(w, h) * 0.19f);
            float sunX = w - sunSz - Math.max(14f, w * 0.09f);
            float sunY = Math.max(12f, h * 0.10f);
            float cx = sunX + sunSz * 0.5f;
            float cy = sunY + sunSz * 0.5f;
            float glowR = sunSz * (1.25f + pulse * 0.38f);
            int glowAlpha = Math.round(95 + pulse * 75);
            glowPaint.setShader(new RadialGradient(
                    cx, cy, glowR,
                    new int[]{Color.argb(glowAlpha, 255, 250, 205), Color.argb(glowAlpha / 2, 255, 234, 0), Color.TRANSPARENT},
                    new float[]{0f, 0.52f, 1f}, Shader.TileMode.CLAMP));
            c.drawCircle(cx, cy, glowR, glowPaint);
            c.drawRoundRect(new RectF(sunX, sunY, sunX + sunSz, sunY + sunSz), 4f, 4f, sunPaint);

            // 3. Two-layer geometric hills landscape (exact Vosoone SVG coordinates)
            float lh = h * 0.48f;
            float ly = h - lh;
            hill1.reset();
            hill1.moveTo(0, ly + lh * 0.80f);
            hill1.lineTo(w * 0.15f, ly + lh * 0.72f);
            hill1.lineTo(w * 0.30f, ly + lh * 0.78f);
            hill1.lineTo(w * 0.50f, ly + lh * 0.65f);
            hill1.lineTo(w * 0.75f, ly + lh * 0.75f);
            hill1.lineTo(w, ly + lh * 0.62f);
            hill1.lineTo(w, h);
            hill1.lineTo(0, h);
            hill1.close();
            hillPaint.setColor(hBack);
            c.drawPath(hill1, hillPaint);

            hill2.reset();
            hill2.moveTo(0, ly + lh * 0.90f);
            hill2.lineTo(w * 0.25f, ly + lh * 0.84f);
            hill2.lineTo(w * 0.50f, ly + lh * 0.92f);
            hill2.lineTo(w * 0.80f, ly + lh * 0.86f);
            hill2.lineTo(w, ly + lh * 0.92f);
            hill2.lineTo(w, h);
            hill2.lineTo(0, h);
            hill2.close();
            hillPaint.setColor(hFront);
            c.drawPath(hill2, hillPaint);

            // 4. Subtle 4px CRT scanlines
            for (int sy = 2; sy < h; sy += 4) {
                c.drawRect(0, sy, w, sy + 2, scanPaint);
            }

            c.restore();
            c.drawRoundRect(new RectF(1f, 1f, w - 1f, h - 1f), radiusPx, radiusPx, rimPaint);

            if (isAttachedToWindow()) {
                postInvalidateDelayed(45);
            }
        }
    }

    /** Crisp 4x7 pixel-block temperature renderer matching Vosoone's pixel SVG digits. */
    public static class PixelTempView extends View {
        private String text = "22°";
        private final Paint paint = new Paint();
        private final Paint shadowPaint = new Paint();

        public PixelTempView(Context ctx) {
            super(ctx);
            paint.setAntiAlias(false);
            paint.setColor(Color.WHITE);
            shadowPaint.setAntiAlias(false);
            shadowPaint.setColor(Color.argb(46, 0, 0, 0));
        }

        public void setText(String t) {
            if (t != null && !t.equals(this.text)) {
                this.text = t;
                invalidate();
            }
        }

        private String[] glyph(char ch) {
            switch (ch) {
                case '0': return new String[]{"1111","1001","1001","1001","1001","1001","1111"};
                case '1': return new String[]{"0010","0110","0010","0010","0010","0010","0111"};
                case '2': return new String[]{"1111","0001","0001","1111","1000","1000","1111"};
                case '3': return new String[]{"1111","0001","0001","1111","0001","0001","1111"};
                case '4': return new String[]{"1001","1001","1001","1111","0001","0001","0001"};
                case '5': return new String[]{"1111","1000","1000","1111","0001","0001","1111"};
                case '6': return new String[]{"1111","1000","1000","1111","1001","1001","1111"};
                case '7': return new String[]{"1111","0001","0001","0010","0010","0010","0010"};
                case '8': return new String[]{"1111","1001","1001","1111","1001","1001","1111"};
                case '9': return new String[]{"1111","1001","1001","1111","0001","0001","1111"};
                case '-': return new String[]{"0000","0000","0000","1111","0000","0000","0000"};
                case '°': return new String[]{"0110","1001","1001","0110","0000","0000","0000"};
                default:  return new String[]{"0000","0000","0000","0000","0000","0000","0000"};
            }
        }

        @Override
        protected void onDraw(Canvas c) {
            int h = getHeight();
            if (h <= 0 || text == null || text.isEmpty()) return;
            float cell = Math.max(3f, (h - 4f) / 7f);
            float x = 0f;
            for (int i = 0; i < text.length(); i++) {
                String[] g = glyph(text.charAt(i));
                for (int r = 0; r < g.length; r++) {
                    String row = g[r];
                    for (int col = 0; col < row.length(); col++) {
                        if (row.charAt(col) == '1') {
                            float rx = x + col * cell;
                            float ry = r * cell;
                            c.drawRect(rx + 2f, ry + 2f, rx + cell + 2f, ry + cell + 2f, shadowPaint);
                            c.drawRect(rx, ry, rx + cell, ry + cell, paint);
                        }
                    }
                }
                x += 5f * cell;
            }
        }
    }

    /**
     * MagicUI-inspired Animated Circular Progress Ring for peripheral batteries & PC system metrics.
     * Automatically scales ring, centered vector icon, bold percentage (with charging bolt), and label.
     */
    public static class CircularRingView extends View {
        private final Paint trackPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Paint arcPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Paint iconPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Paint iconFillPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Paint numPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Paint pctPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Paint lblPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Paint boltPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final RectF arcRect = new RectF();
        private final Path boltPath = new Path();

        private float animPct = 0f;
        private int targetPct = 0;
        private int ringColor = Color.parseColor("#38BDF8");
        private String iconKind = "cpu";
        private String labelText = "";
        private boolean charging = false;
        private boolean empty = false;
        private ValueAnimator animator;

        public CircularRingView(Context ctx) {
            super(ctx);
            trackPaint.setStyle(Paint.Style.STROKE);
            trackPaint.setColor(Color.parseColor("#27272C"));
            trackPaint.setStrokeCap(Paint.Cap.ROUND);

            arcPaint.setStyle(Paint.Style.STROKE);
            arcPaint.setColor(ringColor);
            arcPaint.setStrokeCap(Paint.Cap.ROUND);

            iconPaint.setStyle(Paint.Style.STROKE);
            iconPaint.setColor(Color.parseColor("#E4E4E7"));
            iconPaint.setStrokeCap(Paint.Cap.ROUND);
            iconPaint.setStrokeJoin(Paint.Join.ROUND);

            iconFillPaint.setStyle(Paint.Style.FILL);
            iconFillPaint.setColor(Color.parseColor("#E4E4E7"));

            numPaint.setColor(Color.parseColor("#FAFAFA"));
            numPaint.setTypeface(Typeface.DEFAULT_BOLD);
            numPaint.setTextAlign(Paint.Align.LEFT);

            pctPaint.setColor(Color.parseColor("#A1A1AA"));
            pctPaint.setTypeface(Typeface.DEFAULT_BOLD);
            pctPaint.setTextAlign(Paint.Align.LEFT);

            lblPaint.setColor(Color.parseColor("#CBD5E1"));
            lblPaint.setTypeface(Typeface.DEFAULT_BOLD);
            lblPaint.setTextAlign(Paint.Align.CENTER);

            boltPaint.setStyle(Paint.Style.FILL);
            boltPaint.setColor(Color.parseColor("#38BDF8"));
        }

        public void setData(int pct, int color, String icon, String label, boolean isCharging, boolean isEmpty) {
            int clamped = Math.max(0, Math.min(100, pct));
            boolean changed = (clamped != targetPct || color != ringColor
                    || !iconKind.equals(icon) || !labelText.equals(label)
                    || charging != isCharging || empty != isEmpty);
            if (!changed) return;

            this.ringColor = color;
            this.arcPaint.setColor(color);
            this.iconKind = icon != null ? icon : "cpu";
            this.labelText = label != null ? label : "";
            this.charging = isCharging;
            this.empty = isEmpty;

            if (clamped != targetPct) {
                float from = animPct;
                targetPct = clamped;
                if (animator != null) animator.cancel();
                animator = ValueAnimator.ofFloat(from, (float) clamped);
                animator.setDuration(520);
                animator.setInterpolator(new DecelerateInterpolator(2f));
                animator.addUpdateListener(a -> {
                    animPct = (Float) a.getAnimatedValue();
                    invalidate();
                });
                animator.start();
            } else {
                invalidate();
            }
        }

        @Override
        protected void onDraw(Canvas c) {
            int w = getWidth();
            int h = getHeight();
            if (w <= 8 || h <= 8) return;

            float pad = Math.max(2f, Math.min(w, h) * 0.04f);
            // Reserve guaranteed vertical space for percentage and label (CPU/内存/GPU/电池) so label NEVER gets clipped!
            float lblSize = Math.max(9.5f, Math.min(w * 0.19f, h * 0.155f));
            float numSize = Math.max(10.5f, Math.min(w * 0.23f, h * 0.19f));
            float textBlockH = numSize * 1.12f + lblSize * 1.25f;
            float availRingH = Math.max(16f, h - pad * 2f - textBlockH - 3f);
            float ringDia = Math.max(16f, Math.min(w - pad * 2f, availRingH));
            float stroke = Math.max(3.2f, ringDia * 0.14f);
            trackPaint.setStrokeWidth(stroke);
            arcPaint.setStrokeWidth(stroke);

            float cx = w * 0.5f;
            float totalContentH = ringDia + 3f + textBlockH;
            float topY = Math.max(pad, (h - totalContentH) * 0.5f);
            float cy = topY + ringDia * 0.5f;
            float rad = Math.max(4f, (ringDia - stroke) * 0.5f);

            arcRect.set(cx - rad, cy - rad, cx + rad, cy + rad);
            c.drawCircle(cx, cy, rad, trackPaint);
            if (!empty && animPct > 0.2f) {
                float sweep = 360f * (animPct / 100f);
                c.drawArc(arcRect, -90f, sweep, false, arcPaint);
            }

            // Centered vector icon inside ring
            float iconSize = rad * 0.84f;
            iconPaint.setStrokeWidth(Math.max(1.4f, iconSize * 0.11f));
            drawCenterIcon(c, iconKind, cx, cy, iconSize * 0.5f);

            // Bold value row: [bolt] 82 %
            float pctSize = numSize * 0.68f;
            numPaint.setTextSize(numSize);
            pctPaint.setTextSize(pctSize);
            String numStr = empty ? "--" : String.valueOf(targetPct);
            float numW = numPaint.measureText(numStr);
            float pctW = pctPaint.measureText("%");
            float boltW = charging ? numSize * 0.58f : 0f;
            float totalW = boltW + numW + pctW + (charging ? 2f : 0f);
            float valBaseY = topY + ringDia + 3f + numSize * 0.96f;
            float startX = cx - totalW * 0.5f;

            if (charging && !empty) {
                float bx = startX + boltW * 0.45f;
                float by = valBaseY - numSize * 0.42f;
                float bs = numSize * 0.42f;
                boltPath.reset();
                boltPath.moveTo(bx + bs * 0.15f, by - bs);
                boltPath.lineTo(bx - bs * 0.55f, by + bs * 0.08f);
                boltPath.lineTo(bx + bs * 0.02f, by + bs * 0.08f);
                boltPath.lineTo(bx - bs * 0.18f, by + bs);
                boltPath.lineTo(bx + bs * 0.55f, by - bs * 0.08f);
                boltPath.lineTo(bx - bs * 0.02f, by - bs * 0.08f);
                boltPath.close();
                c.drawPath(boltPath, boltPaint);
                startX += boltW + 2f;
            }
            c.drawText(numStr, startX, valBaseY, numPaint);
            c.drawText("%", startX + numW + 1f, valBaseY, pctPaint);

            // Label underneath (ALWAYS drawn & clearly legible)
            lblPaint.setTextSize(lblSize);
            String lbl = labelText;
            if (lbl.length() > 7) lbl = lbl.substring(0, 6) + "…";
            float lblY = Math.min(h - 2f, valBaseY + lblSize * 1.18f);
            c.drawText(lbl, cx, lblY, lblPaint);
        }

        private void drawCenterIcon(Canvas c, String kind, float cx, float cy, float r) {
            RectF rf = new RectF();
            switch (kind) {
                case "phone":
                    rf.set(cx - r * 0.52f, cy - r * 0.88f, cx + r * 0.52f, cy + r * 0.88f);
                    c.drawRoundRect(rf, r * 0.22f, r * 0.22f, iconPaint);
                    c.drawCircle(cx, cy + r * 0.52f, Math.max(1.2f, r * 0.10f), iconFillPaint);
                    break;
                case "tablet":
                    rf.set(cx - r * 0.72f, cy - r * 0.78f, cx + r * 0.72f, cy + r * 0.78f);
                    c.drawRoundRect(rf, r * 0.18f, r * 0.18f, iconPaint);
                    c.drawCircle(cx, cy + r * 0.48f, Math.max(1.2f, r * 0.09f), iconFillPaint);
                    break;
                case "laptop":
                    rf.set(cx - r * 0.75f, cy - r * 0.58f, cx + r * 0.75f, cy + r * 0.34f);
                    c.drawRoundRect(rf, r * 0.15f, r * 0.15f, iconPaint);
                    c.drawLine(cx - r * 0.95f, cy + r * 0.62f, cx + r * 0.95f, cy + r * 0.62f, iconPaint);
                    break;
                case "headphones":
                    rf.set(cx - r * 0.76f, cy - r * 0.76f, cx + r * 0.76f, cy + r * 0.76f);
                    c.drawArc(rf, 180f, 180f, false, iconPaint);
                    rf.set(cx - r * 0.88f, cy + r * 0.04f, cx - r * 0.44f, cy + r * 0.76f);
                    c.drawRoundRect(rf, r * 0.16f, r * 0.16f, iconPaint);
                    rf.set(cx + r * 0.44f, cy + r * 0.04f, cx + r * 0.88f, cy + r * 0.76f);
                    c.drawRoundRect(rf, r * 0.16f, r * 0.16f, iconPaint);
                    break;
                case "watch":
                    rf.set(cx - r * 0.52f, cy - r * 0.58f, cx + r * 0.52f, cy + r * 0.58f);
                    c.drawRoundRect(rf, r * 0.22f, r * 0.22f, iconPaint);
                    c.drawLine(cx - r * 0.26f, cy - r * 0.90f, cx + r * 0.26f, cy - r * 0.90f, iconPaint);
                    c.drawLine(cx - r * 0.26f, cy + r * 0.90f, cx + r * 0.26f, cy + r * 0.90f, iconPaint);
                    c.drawLine(cx, cy - r * 0.24f, cx, cy + r * 0.06f, iconPaint);
                    c.drawLine(cx, cy + r * 0.06f, cx + r * 0.22f, cy + r * 0.18f, iconPaint);
                    break;
                case "gamepad":
                    rf.set(cx - r * 0.86f, cy - r * 0.44f, cx + r * 0.86f, cy + r * 0.52f);
                    c.drawRoundRect(rf, r * 0.36f, r * 0.36f, iconPaint);
                    c.drawLine(cx - r * 0.46f, cy - r * 0.12f, cx - r * 0.46f, cy + r * 0.22f, iconPaint);
                    c.drawLine(cx - r * 0.63f, cy + r * 0.05f, cx - r * 0.29f, cy + r * 0.05f, iconPaint);
                    c.drawCircle(cx + r * 0.34f, cy - r * 0.04f, Math.max(1.2f, r * 0.10f), iconFillPaint);
                    c.drawCircle(cx + r * 0.56f, cy + r * 0.12f, Math.max(1.2f, r * 0.10f), iconFillPaint);
                    break;
                case "mouse":
                    rf.set(cx - r * 0.52f, cy - r * 0.85f, cx + r * 0.52f, cy + r * 0.85f);
                    c.drawRoundRect(rf, r * 0.52f, r * 0.52f, iconPaint);
                    c.drawLine(cx, cy - r * 0.44f, cx, cy - r * 0.10f, iconPaint);
                    break;
                case "keyboard":
                    rf.set(cx - r * 0.85f, cy - r * 0.52f, cx + r * 0.85f, cy + r * 0.52f);
                    c.drawRoundRect(rf, r * 0.18f, r * 0.18f, iconPaint);
                    c.drawLine(cx - r * 0.48f, cy + r * 0.18f, cx + r * 0.48f, cy + r * 0.18f, iconPaint);
                    break;
                case "speaker":
                    rf.set(cx - r * 0.56f, cy - r * 0.85f, cx + r * 0.56f, cy + r * 0.85f);
                    c.drawRoundRect(rf, r * 0.22f, r * 0.22f, iconPaint);
                    c.drawCircle(cx, cy + r * 0.22f, r * 0.28f, iconPaint);
                    c.drawCircle(cx, cy - r * 0.42f, Math.max(1.2f, r * 0.10f), iconFillPaint);
                    break;
                case "memory":
                    rf.set(cx - r * 0.86f, cy - r * 0.46f, cx + r * 0.86f, cy + r * 0.38f);
                    c.drawRoundRect(rf, r * 0.15f, r * 0.15f, iconPaint);
                    c.drawLine(cx - r * 0.44f, cy - r * 0.14f, cx - r * 0.44f, cy + r * 0.08f, iconPaint);
                    c.drawLine(cx, cy - r * 0.14f, cx, cy + r * 0.08f, iconPaint);
                    c.drawLine(cx + r * 0.44f, cy - r * 0.14f, cx + r * 0.44f, cy + r * 0.08f, iconPaint);
                    c.drawLine(cx - r * 0.48f, cy + r * 0.38f, cx - r * 0.48f, cy + r * 0.68f, iconPaint);
                    c.drawLine(cx, cy + r * 0.38f, cx, cy + r * 0.68f, iconPaint);
                    c.drawLine(cx + r * 0.48f, cy + r * 0.38f, cx + r * 0.48f, cy + r * 0.68f, iconPaint);
                    break;
                case "gpu":
                    rf.set(cx - r * 0.86f, cy - r * 0.48f, cx + r * 0.86f, cy + r * 0.46f);
                    c.drawRoundRect(rf, r * 0.15f, r * 0.15f, iconPaint);
                    c.drawCircle(cx - r * 0.28f, cy, r * 0.24f, iconPaint);
                    c.drawCircle(cx + r * 0.38f, cy, r * 0.18f, iconPaint);
                    break;
                case "battery":
                    rf.set(cx - r * 0.82f, cy - r * 0.46f, cx + r * 0.62f, cy + r * 0.46f);
                    c.drawRoundRect(rf, r * 0.18f, r * 0.18f, iconPaint);
                    c.drawLine(cx + r * 0.84f, cy - r * 0.20f, cx + r * 0.84f, cy + r * 0.20f, iconPaint);
                    break;
                case "disk":
                    rf.set(cx - r * 0.72f, cy - r * 0.72f, cx + r * 0.72f, cy + r * 0.72f);
                    c.drawRoundRect(rf, r * 0.25f, r * 0.25f, iconPaint);
                    c.drawLine(cx - r * 0.72f, cy, cx + r * 0.72f, cy, iconPaint);
                    break;
                default: // cpu
                    rf.set(cx - r * 0.56f, cy - r * 0.56f, cx + r * 0.56f, cy + r * 0.56f);
                    c.drawRoundRect(rf, r * 0.16f, r * 0.16f, iconPaint);
                    rf.set(cx - r * 0.24f, cy - r * 0.24f, cx + r * 0.24f, cy + r * 0.24f);
                    c.drawRect(rf, iconPaint);
                    c.drawLine(cx - r * 0.24f, cy - r * 0.88f, cx - r * 0.24f, cy - r * 0.56f, iconPaint);
                    c.drawLine(cx + r * 0.24f, cy - r * 0.88f, cx + r * 0.24f, cy - r * 0.56f, iconPaint);
                    c.drawLine(cx - r * 0.24f, cy + r * 0.56f, cx - r * 0.24f, cy + r * 0.88f, iconPaint);
                    c.drawLine(cx + r * 0.24f, cy + r * 0.56f, cx + r * 0.24f, cy + r * 0.88f, iconPaint);
                    c.drawLine(cx - r * 0.88f, cy - r * 0.24f, cx - r * 0.56f, cy - r * 0.24f, iconPaint);
                    c.drawLine(cx - r * 0.88f, cy + r * 0.24f, cx - r * 0.56f, cy + r * 0.24f, iconPaint);
                    c.drawLine(cx + r * 0.56f, cy - r * 0.24f, cx + r * 0.88f, cy - r * 0.24f, iconPaint);
                    c.drawLine(cx + r * 0.56f, cy + r * 0.24f, cx + r * 0.88f, cy + r * 0.24f, iconPaint);
                    break;
            }
        }
    }

    /**
     * NumberFlow-inspired vertical rolling digit view for Agent balance & usage.
     */
    public static class NumberFlowView extends View {
        private final Paint paint = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final float maxTextSizePx;
        private boolean centerHoriz = false;
        private String prevText = "¥0.00";
        private String curText = "¥0.00";
        private float progress = 1f;
        private ValueAnimator anim;

        public NumberFlowView(Context ctx, float textSizePx) {
            this(ctx, textSizePx, false);
        }

        public NumberFlowView(Context ctx, float textSizePx, boolean centerHoriz) {
            super(ctx);
            this.maxTextSizePx = textSizePx;
            this.centerHoriz = centerHoriz;
            paint.setColor(Color.parseColor("#FAFAFA"));
            paint.setTypeface(Typeface.DEFAULT_BOLD);
            paint.setTextSize(textSizePx);
        }

        public void setValueText(String next) {
            if (next == null) next = "";
            if (next.equals(curText)) return;
            boolean lenChanged = next.length() != curText.length();
            prevText = curText;
            curText = next;
            if (lenChanged) requestLayout();
            if (anim != null) anim.cancel();
            progress = 0f;
            anim = ValueAnimator.ofFloat(0f, 1f);
            anim.setDuration(580);
            anim.setInterpolator(new DecelerateInterpolator(2.2f));
            anim.addUpdateListener(a -> {
                progress = (Float) a.getAnimatedValue();
                invalidate();
            });
            anim.start();
        }

        @Override
        protected void onMeasure(int wSpec, int hSpec) {
            paint.setTextSize(maxTextSizePx);
            Paint.FontMetrics fm = paint.getFontMetrics();
            int h = (int) Math.ceil(fm.descent - fm.ascent) + 6;
            int w = (int) Math.ceil(paint.measureText(curText)) + 12;
            setMeasuredDimension(resolveSize(w, wSpec), resolveSize(h, hSpec));
        }

        @Override
        protected void onDraw(Canvas c) {
            int w = getWidth();
            int h = getHeight();
            if (w <= 4 || h <= 4 || curText.isEmpty()) return;

            // Dynamically fit font size to both card width/height AND text length
            float availW = Math.max(12f, w - 8f);
            float availH = Math.max(12f, h * 0.86f);
            float fitSize = Math.min(maxTextSizePx, availH);
            paint.setTextSize(fitSize);
            float measuredW = paint.measureText(curText);
            if (measuredW > availW && measuredW > 1f) {
                fitSize = Math.max(10f, fitSize * (availW / measuredW));
                paint.setTextSize(fitSize);
                measuredW = paint.measureText(curText);
            }

            Paint.FontMetrics fm = paint.getFontMetrics();
            float baseY = (h - (fm.ascent + fm.descent)) * 0.5f;
            float lineH = fm.descent - fm.ascent;
            float x = centerHoriz ? Math.max(2f, (w - measuredW) * 0.5f) : 0f;
            for (int i = 0; i < curText.length(); i++) {
                char nc = curText.charAt(i);
                String ns = String.valueOf(nc);
                float cw = paint.measureText(ns);
                char oc = (i < prevText.length()) ? prevText.charAt(i) : nc;
                if (nc >= '0' && nc <= '9' && oc != nc && progress < 1f) {
                    c.save();
                    c.clipRect(x - 1f, 0f, x + cw + 1f, h);
                    float dyOld = -progress * lineH;
                    float dyNew = (1f - progress) * lineH;
                    paint.setAlpha((int) (255 * (1f - progress)));
                    c.drawText(String.valueOf(oc), x, baseY + dyOld, paint);
                    paint.setAlpha((int) (255 * progress));
                    c.drawText(ns, x, baseY + dyNew, paint);
                    paint.setAlpha(255);
                    c.restore();
                } else {
                    paint.setAlpha(255);
                    c.drawText(ns, x, baseY, paint);
                }
                x += cw;
            }
        }
    }

    /**
     * Tremor-inspired smooth AreaChart with dashed horizontal gridlines and vertical gradient fill.
     */
    public static class TremorAreaChartView extends View {
        private final Paint gridPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Paint linePaint = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Paint fillPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Paint dotPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Paint dotRingPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Path linePath = new Path();
        private final Path fillPath = new Path();
        private float[] values = new float[]{0f, 0f, 0f, 0f, 0f, 0f, 0f};
        private final int accentColor;

        public TremorAreaChartView(Context ctx, int accent) {
            super(ctx);
            this.accentColor = accent;
            gridPaint.setColor(Color.parseColor("#18FFFFFF"));
            gridPaint.setStrokeWidth(1.5f);
            linePaint.setStyle(Paint.Style.STROKE);
            linePaint.setStrokeWidth(3.2f);
            linePaint.setColor(accent);
            linePaint.setStrokeCap(Paint.Cap.ROUND);
            linePaint.setStrokeJoin(Paint.Join.ROUND);
            fillPaint.setStyle(Paint.Style.FILL);
            dotPaint.setColor(accent);
            dotRingPaint.setColor(Color.parseColor("#0E1015"));
            dotRingPaint.setStyle(Paint.Style.STROKE);
            dotRingPaint.setStrokeWidth(2.4f);
        }

        public void setValues(float[] next) {
            if (next != null && next.length >= 2) {
                this.values = next;
                invalidate();
            }
        }

        @Override
        protected void onDraw(Canvas c) {
            int w = getWidth();
            int h = getHeight();
            if (w <= 8 || h <= 8 || values == null || values.length < 2) return;

            float strokeW = Math.max(2.2f, Math.min(4.4f, h * 0.042f));
            linePaint.setStrokeWidth(strokeW);

            // Subtle horizontal dashed gridlines
            int gridLines = h >= 60 ? 3 : 2;
            for (int g = 1; g <= gridLines; g++) {
                float gy = h * (g / (float) (gridLines + 1));
                for (float gx = 2f; gx < w - 2f; gx += 10f) {
                    c.drawLine(gx, gy, Math.min(w - 2f, gx + 5f), gy, gridPaint);
                }
            }

            float maxV = 0.01f;
            for (float v : values) if (v > maxV) maxV = v;
            float padX = 3f;
            float padT = Math.max(4f, h * 0.10f);
            float padB = Math.max(3f, h * 0.07f);
            float usableW = Math.max(1f, w - padX * 2f);
            float usableH = Math.max(1f, h - padT - padB);

            linePath.reset();
            fillPath.reset();
            float prevX = padX;
            float prevY = h - padB - (Math.max(0f, values[0]) / maxV) * usableH;
            linePath.moveTo(prevX, prevY);
            fillPath.moveTo(prevX, h - padB);
            fillPath.lineTo(prevX, prevY);

            float lastX = prevX, lastY = prevY;
            for (int i = 1; i < values.length; i++) {
                float x = padX + (i / (float) (values.length - 1)) * usableW;
                float y = h - padB - (Math.max(0f, values[i]) / maxV) * usableH;
                float cx = (prevX + x) * 0.5f;
                linePath.cubicTo(cx, prevY, cx, y, x, y);
                fillPath.cubicTo(cx, prevY, cx, y, x, y);
                prevX = x;
                prevY = y;
                lastX = x;
                lastY = y;
            }
            fillPath.lineTo(lastX, h - padB);
            fillPath.close();

            int topCol = Color.argb(105, 56, 189, 248);
            int botCol = Color.argb(0, 59, 130, 246);
            fillPaint.setShader(new LinearGradient(0, padT, 0, h - padB, topCol, botCol, Shader.TileMode.CLAMP));
            linePaint.setShader(new LinearGradient(padX, 0, w - padX, 0,
                    new int[]{Color.parseColor("#60A5FA"), Color.parseColor("#38BDF8"), Color.parseColor("#34D399")},
                    null, Shader.TileMode.CLAMP));
            c.drawPath(fillPath, fillPaint);
            c.drawPath(linePath, linePaint);
            float dotR = Math.max(3f, Math.min(5f, h * 0.05f));
            dotPaint.setColor(Color.argb(65, 52, 211, 153));
            c.drawCircle(lastX, lastY, dotR * 2f, dotPaint);
            dotPaint.setColor(Color.parseColor("#34D399"));
            c.drawCircle(lastX, lastY, dotR, dotPaint);
            c.drawCircle(lastX, lastY, dotR, dotRingPaint);
        }
    }

    /**
     * 21st.dev Activity Heatmap inspired 7-row rounded-square contribution grid.
     */
    public static class ActivityHeatmapView extends View {
        private static final int[] PALETTE = new int[]{
            Color.parseColor("#1D2028"),
            Color.parseColor("#0E4429"),
            Color.parseColor("#006D32"),
            Color.parseColor("#26A641"),
            Color.parseColor("#39D353"),
        };
        private final Paint cellPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final RectF cellRect = new RectF();
        private int[] levels = new int[70];

        public ActivityHeatmapView(Context ctx) {
            super(ctx);
            cellPaint.setStyle(Paint.Style.FILL);
        }

        public void setLevels(int[] next) {
            if (next != null && next.length > 0) {
                this.levels = next;
                invalidate();
            }
        }

        @Override
        protected void onDraw(Canvas c) {
            int w = getWidth();
            int h = getHeight();
            if (w <= 10 || h <= 10 || levels == null || levels.length == 0) return;

            int rows = 7;
            float gap = Math.max(2.5f, Math.min(5f, Math.min(w, h) * 0.032f));
            // Size squares from available height, then dynamically fit as many week columns as width allows!
            float szFromH = (h - gap * (rows - 1)) / rows;
            int maxAvailCols = Math.max(1, levels.length / rows);
            int fitCols = Math.max(5, Math.min(maxAvailCols, (int) Math.floor((w + gap) / Math.max(4f, szFromH + gap))));
            float szFromW = (w - gap * (fitCols - 1)) / fitCols;
            float sz = Math.max(3f, Math.min(szFromH, szFromW));
            float totalW = fitCols * sz + (fitCols - 1) * gap;
            float totalH = rows * sz + (rows - 1) * gap;
            float ox = (w - totalW) * 0.5f;
            float oy = (h - totalH) * 0.5f;
            float rad = Math.max(2f, sz * 0.24f);

            int need = fitCols * rows;
            int startIdx = Math.max(0, levels.length - need);
            for (int i = 0; i < need; i++) {
                int srcIdx = startIdx + i;
                int lv = (srcIdx < levels.length) ? Math.max(0, Math.min(4, levels[srcIdx])) : 0;
                int col = i / rows;
                int row = i % rows;
                cellPaint.setColor(PALETTE[lv]);
                float x = ox + col * (sz + gap);
                float y = oy + row * (sz + gap);
                cellRect.set(x, y, x + sz, y + sz);
                c.drawRoundRect(cellRect, rad, rad, cellPaint);
            }
        }
    }

    /**
     * Liquid Glass (glinui-inspired) frosted translucent Drawable with brand radial bloom,
     * top specular refraction rim, dynamic corner radius for Morphing animations, and diagonal sheen sweep.
     * Using Drawable avoids stretching WRAP_CONTENT FrameLayout containers to fullscreen height.
     */
    public static class LiquidGlassDrawable extends android.graphics.drawable.Drawable {
        private final Paint fillPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Paint glowPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Paint topMistPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Paint borderPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Paint sheenPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final RectF rect = new RectF();
        private final Path clipPath = new Path();

        private int accentColor = Color.parseColor("#38BDF8");
        private float cornerRadiusPx = 40f;
        private float sheenPos = -1f;
        private ValueAnimator sheenAnim;

        public LiquidGlassDrawable(Context ctx) {
            borderPaint.setStyle(Paint.Style.STROKE);
            borderPaint.setStrokeWidth(Math.max(2f, ctx.getResources().getDisplayMetrics().density * 1.1f));
        }

        public void setAccentColor(int color) {
            this.accentColor = color;
            invalidateSelf();
        }

        public void setCornerRadiusPx(float r) {
            this.cornerRadiusPx = r;
            invalidateSelf();
        }

        public void triggerSheen() {
            if (sheenAnim != null) sheenAnim.cancel();
            sheenAnim = ValueAnimator.ofFloat(0f, 1f);
            sheenAnim.setDuration(720);
            sheenAnim.setInterpolator(new DecelerateInterpolator(1.8f));
            sheenAnim.addUpdateListener(a -> {
                sheenPos = (Float) a.getAnimatedValue();
                invalidateSelf();
            });
            sheenAnim.addListener(new android.animation.AnimatorListenerAdapter() {
                @Override
                public void onAnimationEnd(android.animation.Animator animation) {
                    sheenPos = -1f;
                    invalidateSelf();
                }
            });
            sheenAnim.start();
        }

        @Override
        public void draw(Canvas c) {
            android.graphics.Rect b = getBounds();
            int w = b.width();
            int h = b.height();
            if (w <= 0 || h <= 0) return;

            float inset = borderPaint.getStrokeWidth() * 0.5f;
            rect.set(b.left + inset, b.top + inset, b.right - inset, b.bottom - inset);
            float rad = Math.min(cornerRadiusPx, Math.min(w, h) * 0.5f);

            clipPath.reset();
            clipPath.addRoundRect(rect, rad, rad, Path.Direction.CW);
            c.save();
            c.clipPath(clipPath);

            // 1. Translucent Liquid Glass base tint
            fillPaint.setShader(new LinearGradient(
                    rect.left, rect.top, rect.left + w * 0.35f, rect.bottom,
                    Color.argb(214, 28, 36, 54),
                    Color.argb(198, 14, 18, 30),
                    Shader.TileMode.CLAMP));
            c.drawRoundRect(rect, rad, rad, fillPaint);

            // 2. Soft brand-tinted radial bloom from top-left
            int glowA = Color.argb(82, Color.red(accentColor), Color.green(accentColor), Color.blue(accentColor));
            glowPaint.setShader(new android.graphics.RadialGradient(
                    rect.left + w * 0.16f, rect.top + h * 0.08f, Math.max(w * 0.55f, h * 1.4f),
                    glowA, Color.TRANSPARENT, Shader.TileMode.CLAMP));
            c.drawRect(rect, glowPaint);

            // 3. Subtle upper frosted reflection band
            topMistPaint.setShader(new LinearGradient(
                    rect.left, rect.top, rect.left, rect.top + h * 0.45f,
                    Color.argb(38, 255, 255, 255),
                    Color.TRANSPARENT,
                    Shader.TileMode.CLAMP));
            c.drawRect(rect.left, rect.top, rect.right, rect.top + h * 0.45f, topMistPaint);

            // 4. Animated diagonal glass sheen sweep
            if (sheenPos >= 0f && sheenPos <= 1f) {
                float sx = rect.left - w * 0.4f + sheenPos * (w * 1.8f);
                float band = w * 0.34f;
                sheenPaint.setShader(new LinearGradient(
                        sx - band, rect.top, sx + band, rect.top + h * 0.7f,
                        new int[]{Color.TRANSPARENT, Color.argb(66, 255, 255, 255), Color.TRANSPARENT},
                        new float[]{0f, 0.5f, 1f},
                        Shader.TileMode.CLAMP));
                c.drawRect(rect, sheenPaint);
            }
            c.restore();

            // 5. Luminous glass refraction border
            borderPaint.setShader(new LinearGradient(
                    rect.left, rect.top, rect.left, rect.bottom,
                    Color.argb(110, 255, 255, 255),
                    Color.argb(28, 255, 255, 255),
                    Shader.TileMode.CLAMP));
            c.drawRoundRect(rect, rad, rad, borderPaint);
        }

        @Override
        public void setAlpha(int alpha) {
            fillPaint.setAlpha(alpha);
            invalidateSelf();
        }

        @Override
        public void setColorFilter(android.graphics.ColorFilter colorFilter) {
            fillPaint.setColorFilter(colorFilter);
            invalidateSelf();
        }

        @Override
        public int getOpacity() {
            return android.graphics.PixelFormat.TRANSLUCENT;
        }
    }
}
