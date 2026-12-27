// What library.jvm.api and library.source.api here were written from, by android/api_dump: this file in
// android_library, its AAR built, and the lines of its package kept.
package com.jonghyunkim.nativetoolkit.extra

@Deprecated("Use B.") class Old(val a: Int)
class Mixed @Deprecated("Use the other.") constructor(val name: String, count: Int = 1) {
    constructor(name: String) : this(name, 2)
    @Deprecated("x") val gone: Int = 1
    @Deprecated("x", level = DeprecationLevel.ERROR) fun stopped() {}
    @Deprecated("x") fun warned(first: String?, second: List<String?>) {}
    @JvmField val field: Int = 3
    var state: Int = 0
        private set
    var open: String? = null
    internal fun hidden() {}
    @PublishedApi internal fun published() {}
    companion object {
        const val LIMIT = 5
        const val NAME = "a \"b\"\n"
        @JvmStatic fun make(): Mixed = Mixed("a")
    }
}
enum class Level { LOW, @Deprecated("x") HIGH }
@JvmInline value class Id(val raw: Long)
abstract class Base {
    abstract fun must(): Int
    protected open fun may(id: Id): Id = id
    protected abstract val size: Int
    open var changing: Int = 0
        protected set
}
interface Plan<in T : Any, out R> where T : Comparable<@UnsafeVariance T> {
    fun run(input: T): R?
    fun extra(): Int = 1
    suspend fun wait(vararg names: String): Unit
}
fun interface Act { fun act(value: Int) }
annotation class Note(val text: String)
typealias Done = (Boolean) -> Unit
@Deprecated("x", level = DeprecationLevel.ERROR) typealias Stopped = Int
@Deprecated("x") typealias Warned = Int
const val TOP = 7L
inline fun <reified T : CharSequence> T.twice(crossinline block: (T) -> Unit, noinline other: () -> Unit = {}): Pair<T, T> { block(this); other(); return this to this }
infix fun Int.plusOne(other: Int): Int = this + other
val String.half: String get() = substring(0, length / 2)
object Single { fun go() {} }
sealed interface Kind { data object A : Kind; data class B(val n: Int) : Kind }
abstract class Screen : Thread() { abstract fun title(): String }
internal class Inside { class Nested; inline fun <reified T> no(): T = TODO() }
