package cn.argjiemi.rubbish

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.*
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

val palettes = listOf("松绿", "靛蓝", "石墨")

@Composable
fun JournalTheme(palette: String, content: @Composable () -> Unit) {
    val dark = isSystemInDarkTheme()
    val (ink, tint, night) = when (palette) {
        "靛蓝" -> Triple(Color(0xff384e8c), Color(0xffe2e8ff), Color(0xffb6c6ff))
        "石墨" -> Triple(Color(0xff47545a), Color(0xffe0e8eb), Color(0xffc2ccd0))
        else -> Triple(Color(0xff196044), Color(0xffdcefe1), Color(0xff9bd8af))
    }
    val colors = if (dark) darkColorScheme(primary=night, onPrimary=Color(0xff14231b),
        secondary=night, secondaryContainer=ink, onSecondaryContainer=Color.White,
        primaryContainer=ink, onPrimaryContainer=Color.White, surface=Color(0xff151917),
        background=Color(0xff151917), onSurface=Color(0xffe6eae6),
        surfaceVariant=Color(0xff28302d), onSurfaceVariant=Color(0xffc1cbc4))
    else lightColorScheme(primary=ink, onPrimary=Color.White, secondary=ink,
        secondaryContainer=tint, onSecondaryContainer=Color(0xff172822), primaryContainer=tint,
        onPrimaryContainer=Color(0xff172822), surface=Color(0xfffafbf8),
        background=Color(0xfffafbf8), onSurface=Color(0xff16221d),
        surfaceVariant=Color(0xffedf1eb), onSurfaceVariant=Color(0xff4a5650),
        outlineVariant=Color(0xffcbd4cd))
    MaterialTheme(colorScheme = colors, content = content)
}

@Composable
fun Masthead(title: String, overline: String) {
    val colors = MaterialTheme.colorScheme
    Box(Modifier.fillMaxWidth().clip(RoundedCornerShape(18.dp)).background(colors.primaryContainer)) {
        Canvas(Modifier.align(Alignment.CenterEnd).size(96.dp)) {
            val w = size.width
            for (i in 0..3) {
                drawArc(colors.primary.copy(alpha = 0.18f), 105f, 186f, false,
                    Offset(w * (.18f + i * .12f), -w * .42f),
                    Size(w * 1.15f, w * 1.55f), style=Stroke(width = 1.3.dp.toPx()))
            }
        }
        Column(Modifier.padding(horizontal=22.dp, vertical=17.dp)) {
            Text(overline, color=colors.primary, style=MaterialTheme.typography.labelMedium,
                letterSpacing=1.5.sp, fontFamily=FontFamily.Monospace)
            Spacer(Modifier.height(5.dp))
            Text(title, color=colors.onPrimaryContainer, style=MaterialTheme.typography.headlineMedium,
                fontWeight=FontWeight.Bold, modifier=Modifier.semantics { heading() })
        }
    }
}

@Composable
fun Notice(message: String, action: String? = null, onAction: () -> Unit = {}) {
    Column(Modifier.fillMaxWidth().padding(vertical=15.dp), verticalArrangement=Arrangement.spacedBy(8.dp)) {
        Text(message, style=MaterialTheme.typography.bodyMedium, color=MaterialTheme.colorScheme.onSurfaceVariant)
        if (action != null) OutlinedButton(onClick=onAction) { Text(action) }
    }
}

@Composable
fun Loading(label: String) {
    Row(Modifier.fillMaxWidth().padding(vertical=18.dp), verticalAlignment=Alignment.CenterVertically,
        horizontalArrangement=Arrangement.spacedBy(12.dp)) {
        CircularProgressIndicator(Modifier.size(20.dp), strokeWidth=2.dp)
        Text(label, style=MaterialTheme.typography.bodyMedium)
    }
}
