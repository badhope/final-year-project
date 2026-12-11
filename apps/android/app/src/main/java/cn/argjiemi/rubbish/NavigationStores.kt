package cn.argjiemi.rubbish

import androidx.lifecycle.ViewModel
import androidx.lifecycle.ViewModelStore
import androidx.lifecycle.ViewModelStoreOwner

/** Keep a draft while drilling into another page, then clear private state on Back or sign-out. */
internal class NavigationStores : ViewModel() {
    private val stores = mutableMapOf<String, ViewModelStoreOwner>()
    private var identity: Long? = null

    fun owner(uid: Long?, key: String): ViewModelStoreOwner {
        if (uid != identity) {
            clearStores()
            identity = uid
        }
        return stores.getOrPut(key) {
            object : ViewModelStoreOwner {
                override val viewModelStore = ViewModelStore()
            }
        }
    }

    fun remove(key: String) {
        stores.remove(key)?.viewModelStore?.clear()
    }

    private fun clearStores() {
        stores.values.forEach { it.viewModelStore.clear() }
        stores.clear()
    }

    override fun onCleared() {
        clearStores()
    }
}
