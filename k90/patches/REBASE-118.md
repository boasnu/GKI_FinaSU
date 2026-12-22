# K90 (annibale) 6.6.118 补丁重基报告

源码基准：`/root/workspace/k90-118/common-118` = AOSP
`android15-6.6-2026-01_r41`（`git describe --tags` 输出即该 tag；
commit `0908354da` "BACKPORT: mm: swap_cgroup: fix NULL deref in
lookup_swap_cgroup_id on swapless host"）；`Makefile` VERSION=6、
PATCHLEVEL=6、SUBLEVEL=118；`build.config.common` KMI_GENERATION=8；
`build.config.constants` CLANG_VERSION=r510928。`common-118` 全程保持 pristine。

重基日期：2026-12-22。范围：仅 `k90/lz4kd/`、`k90/patches/`、`k90-118/`；
未改动 build.yml / workflows / config / anykernel.sh，未 git commit/push。

## 1. 交付物与 sha256

| 顺序 | 文件 | 作用 | 文件数 / hunk 数 | sha256 |
|---|---|---|---|---|
| 1 | `k90/patches/lz4kd-6.6.118.patch` | crypto/lib/zram 接线 + 内置 zram/zsmalloc/lzo 模块 blacklist | 7 文件 / 11 hunks | `8537ed64106242070059e79be69b145f4de13b98074ba11c04f7927e1929b2b9` |
| 2 | `k90/patches/0001-zram-lz4kds-6.6.118.patch` | LZ4KDS SDDC：13 个新文件 + 6 个修改文件 | 19 文件 / 45 hunks | `ed91d5452bec93670bf7351d41eefe0f2d38d58d332c50604cc8f352b1f26a98` |
| 3 | `k90/patches/0002-zram-default-recomp-zstd.patch` | `CONFIG_ZRAM_DEF_RECOMP_ZSTD` + `default_recompressor` | 2 文件 / 6 hunks | `03d682a6ba17fb6ec9c2e960081c813c88b4b90052a5cf888f0a0dfe5627da3e` |

对照 163 基准（只读，未改）：

| 163 补丁 | sha256 |
|---|---|
| `pipeline/patches/lz4kd/lz4kd-6.6.163.patch` | `d806dcbb8bc2311c72052b180ecfc571e827a77616b7cea874e2b4dc3b91bc25` |
| `pipeline/patches/lz4kds/0001-zram-lz4kds-6.6.163.patch` | `7e31b6e848acf89496c4a18fe4f80bf9d0ed85d99491dfde7cdad2e023f477db` |
| `pipeline/patches/zram/0002-zram-default-recomp-zstd.patch` | `78b611049d1383c039d74a6348f690912e1c2a5132171849e8a66fbf272e52f2` |

`k90/lz4kd/`（16 个文件，无 `.git`）：

```
crypto/lz4k.c
crypto/lz4kd.c
include/linux/lz4k.h
include/linux/lz4kd.h
lib/lz4k/Makefile
lib/lz4k/lz4k_decode.c
lib/lz4k/lz4k_encode.c
lib/lz4k/lz4k_encode_private.h
lib/lz4k/lz4k_private.h
lib/lz4kd/Makefile
lib/lz4kd/lz4kd_decode.c
lib/lz4kd/lz4kd_decode_delta.c
lib/lz4kd/lz4kd_encode.c
lib/lz4kd/lz4kd_encode_delta.c
lib/lz4kd/lz4kd_encode_private.h
lib/lz4kd/lz4kd_private.h
```

## 2. 应用顺序与验证结果

应用顺序固定：`lz4kd → lz4kds → zstd`（`0002` 必须在 `0001` 之后；
若跳过 `lz4kds` 则不能应用 `0002`）。

验证方式：从 pristine `common-118` 复制出 `/root/workspace/k90-118/verify-118`，
先按 build.yml 的流程把 `k90/lz4kd/` 源码复制到 `crypto/`、`include/linux/`、
`lib/lz4k`、`lib/lz4kd`，再按顺序应用 `k90/patches/` 下三个补丁：

```
patch -p1 --fuzz=0 --batch --forward --no-backup-if-mismatch < <patch>
```

结果（日志：`/root/workspace/k90-118/final-verify-delivered.log`；
纯补丁验证日志：`/root/workspace/k90-118/verify-118-apply.log`）：

- 三个补丁均 `rc=0`；输出中无 `offset`、`fuzz`、`FAILED`、`Reversed`；
  无任何 `*.rej` / `*.orig` 残留。
- 应用后树与逐补丁生成的 stage 树（`/root/workspace/k90-118/work-118`）
  在补丁阶段逐文件一致；复制进树的 lz4kd 源码与
  `pipeline/third_party/lz4kd` 逐文件一致。
- 三个 118 补丁的 `+`/`-` 行集合与对应 163 补丁完全一致（逐行 diff 为空），
  即语义改动无遗漏、无额外改动。

Marker 核对（`verify-118`，行号为最终树）：

- `crypto/Makefile`：164 `obj-$(CONFIG_CRYPTO_LZ4K) += lz4k.o`；
  166 `obj-$(CONFIG_CRYPTO_LZ4KD) += lz4kd.o`
- `lib/Makefile`：204–207 LZ4K/LZ4KD 四项
- `lib/Kconfig`：345/348/351/354 `LZ4K_COMPRESS` / `LZ4K_DECOMPRESS` /
  `LZ4KD_COMPRESS` / `LZ4KD_DECOMPRESS`
- `crypto/Kconfig`：1271 `CRYPTO_LZ4K`，1279 `CRYPTO_LZ4KD`
- `drivers/block/zram/zcomp.c`：33 `"lz4k"`，36 `"lz4kd"`，39 `"deflate"`，
  42 `"lz4kds"`；168/218 为 `lz4kds` 的 delta 能力/特殊分支
- `drivers/block/zram/Kconfig`：18 `config ZRAM_SDDC`，28
  `ZRAM_SDDC_KUNIT_TEST`，35 `default ZRAM_DEF_COMP_LZ4KD`，38
  `config ZRAM_DEF_COMP_LZ4KDS`，40 `depends on ZRAM_SDDC`，85
  `default "lz4kds" if ZRAM_DEF_COMP_LZ4KDS`，135
  `config ZRAM_DEF_RECOMP_ZSTD`
- `drivers/block/zram/zram_drv.c`：45–46 `default_recompressor`；988
  `is_static_comp_algorithm()`；1002 `comp_algorithm_set()` 改用 helper；
  2100 `zram_destroy_comps()` 改用 helper；2125–2126
  `zram_reset_device()` 恢复二级默认；2351–2352 `zram_add()` 注册二级默认
- `kernel/module/main.c`：2390 `custom_module_blacklist[]`；2402
  `blacklisted()`；2419 `custom_blacklist:` 标签及 2420–2421 循环；2933
  `load_module()` 中移动后的 `blacklisted(info->name)` 检查
- `drivers/block/zram/sddc/`：13 个新文件（8 个 `sddc/lz4kd/*` + 5 个
  `zram_sddc*`）；`zram_drv.h` 含 `#include "sddc/zram_sddc.h"` 及
  `sddc` / `sddc_lock` / `sddc_lifecycle_lock` 字段
- `lib/lz4kd`（及整个 `k90/lz4kd`）无 `EXPORT_SYMBOL`

未做完整内核编译（不在本任务验证范围；仅做补丁应用 + Kconfig 求值 +
与 163 已构建树的逐文件比对）。

## 3. 逐补丁重基说明与 163 的语义差异

### 3.1 `lz4kd-6.6.118.patch`

- 7 文件、11 hunks、243 行，与 163 版同规模；`+`/`-` 行完全一致。
- hunk 位置差异：
  - `crypto/Kconfig`：118 为 `@@ -1268,6 +1268,22 @@`（163 为 1267；118 在
     `authenc` 处比 163 多一行 `select CRYPTO_NULL`，LZ4 block 整体后移
    1 行）。
  - `kernel/module/main.c`：118 为
    `@@ -2387,13 +2387,26 @@`、`@@ -2402,6 +2415,12 @@`、
    `@@ -2850,10 +2869,6 @@`、`@@ -2914,6 +2929,11 @@`；
    163 为 2594 / 2609 / 3057 / 3121，118 整体提前 **207 行**（163 的
    ELF loader 校验重构在该区域之前增加了约 209 行）。hunk 正文与上下文
    完全一致。
  - 其余文件位置与 163 相同：`lib/Kconfig` 341、`lib/Makefile` 201、
    `crypto/Makefile` 161、`drivers/block/zram/Kconfig` 2 与 17、
    `drivers/block/zram/zcomp.c` 26。
- 语义：无差异。118 的 `early_mod_check()` 仍内含 `blacklisted()` 检查，
  补丁将其移除并在 `load_module()` 调用 `early_mod_check()` 之后重新加入
  （与 163 相同，失败走 `goto free_copy`）。118 中 `info->name` 已在
  `elf_validity_cache_copy()`（1859/1928 行）填充，早于
  `early_mod_check()`，因此移动是安全的。`IS_BUILTIN()` 通过内核强制
  包含的 `include/linux/kconfig.h`（顶层 `Makefile:564`）可用；118 树内
  其他文件（如 `kernel/bpf/core.c`）也直接使用该宏。

### 3.2 `0001-zram-lz4kds-6.6.118.patch`

- 19 文件（13 新 + 6 改）、45 hunks、6513 行，与 163 版同规模；
  `+`/`-` 行完全一致。
- 唯一需要适配的 hunk：163 的 `zram_drv.c` hunk #13（在
  `zram_reset_device()` 末尾补 `mutex_unlock(&zram->sddc_lifecycle_lock);`）。
  原因是 163 把 `comp_algorithm_set(zram, ZRAM_PRIMARY_COMP,
  default_compressor);` 从 `zram_reset_device()` 移到了
  `zram_destroy_comps()`，而 118 仍保留在 `zram_reset_device()` 中
  （`reset_bdev(zram);` 与 `up_write(&zram->init_lock);` 之间），导致旧
  上下文不匹配。重基后的 hunk 为：

  ```diff
  @@ -2041,6 +2109,7 @@ static void zram_reset_device(struct zram *zram)

   	comp_algorithm_set(zram, ZRAM_PRIMARY_COMP, default_compressor);
   	up_write(&zram->init_lock);
  +	mutex_unlock(&zram->sddc_lifecycle_lock);
   }
  ```

  函数入口处的 `mutex_lock()` + `zram_sddc_stop()` 原样应用。锁序不变：
  `sddc_lifecycle_lock` 包住 `init_lock`。
- `zram_drv.c` 其余 hunk 在 118 上原本有 -7/-9/-10/-12 行偏移，原因是
  118 缺少 163 中上游对 `writeback_store()`（`nr_pages` 在 `init_lock`
  内计算并检查 index）、`read_block_state()`（`ts` 移入循环）、
  `bio_endio`（`goto end_bio`）的修改；这些位置不涉及 LZ4KDS 逻辑。
  已针对 118 重新生成精确 diff，全部零 offset。
- 其余 18 个文件应用后与 163 `full-work` 逐字节一致（含 13 个 sddc 新文件、
  zram Kconfig/Makefile/zcomp.c/zcomp.h/zram_drv.h）。

### 3.3 `0002-zram-default-recomp-zstd.patch`

- 2 文件、6 hunks（163 版为 4 hunks）、113 行（163 为 111 行）；`+`/`-`
  行完全一致，多出的 hunk 来自下面 118 的函数结构差异。
- 118 与 163 的差异：118 的 `zram_destroy_comps()` **不**恢复
  `default_compressor`，恢复动作在 `zram_reset_device()` 中；163 则把恢复
  动作移进了 `zram_destroy_comps()`。因此 118 版补丁：
  - `default_recompressor = "zstd"`、`is_static_comp_algorithm()` 与 163
    相同；
  - `comp_algorithm_set()` 与 `zram_destroy_comps()` 的 kfree 判断均改用
    `is_static_comp_algorithm()`；
  - `zram_add()` 中在主算法默认之后注册二级默认 `zstd`（与 163 相同）；
  - 二级默认恢复放在 `zram_reset_device()` 中、紧跟主算法默认恢复之后、
    `up_write(&zram->init_lock)` 之前（而不是像 163 放在
    `zram_destroy_comps()` 内）。
- 语义差异（需知悉）：`disksize_store()` 失败路径会调用
  `zram_destroy_comps()`。在 163 中该函数会同时恢复主/二级默认；在 118
  中它两者都不恢复（118 对主算法原本就是这样，`comp_algs[]` 被清空，
  上游后续版本才把恢复移入 `zram_destroy_comps()`）。本重基补丁保持
  118 的既有行为且主/二级一致；正常 `reset_store`/`zram_reset_device()`
  与 `zram_add()` 路径均会恢复主、二级默认。无导出符号 / KMI ABI 变化。
- Kconfig：`CONFIG_ZRAM_DEF_RECOMP_ZSTD` 追加在 `ZRAM_MULTI_COMP` 之后
  （118 打补丁后 Kconfig 第 135 行起），`depends on ZRAM_MULTI_COMP &&
  CRYPTO_ZSTD`。
- 附带发现：163 的 zstd 补丁 Kconfig hunk 头部是 `@@ -96,3 +96,13 @@`，
  是针对未打 lz4kd/lz4kds 的 pristine Kconfig（98 行）生成的；按
  `lz4kd → lz4kds → zstd` 顺序应用时，118/163 的 zram/Kconfig 在
  lz4kd（+15 行）和 lz4kds（+20 行）之后已增至 133 行，因此该 hunk 实际
  有 +35 行 offset（163 的 dry-run 也是 offsets only）。本 118 补丁按实际
  应用顺序（含 lz4kd+lz4kds）生成，Kconfig hunk 为
  `@@ -131,3 +131,13 @@`，零 offset。

## 4. 额外检查结论

### 4.1 应用后 118 `drivers/block/zram/Kconfig` 的 `ZRAM_DEF_COMP` 默认

- choice 的显式默认是 **`default ZRAM_DEF_COMP_LZ4KD`**（不是 LZ4KDS）。
  lz4kd 补丁把 choice 选项顺序改为 LZO、LZORLE、LZ4、LZ4HC、LZ4K、
  LZ4KD、DEFLATE、842、ZSTD（LZO 被移到最前）。
- `ZRAM_DEF_COMP_LZ4KDS` 是 `bool`，`depends on ZRAM_SDDC`；
  `ZRAM_SDDC` 默认 n，且 `depends on ZRAM` 与
  `ARM64_4K_PAGES || UML`。`ZRAM_DEF_COMP_LZ4KD` 依赖 `CRYPTO_LZ4KD`。
- 用宿主 gcc 在 out-of-tree 目录实际执行 `make ARCH=arm64 gki_defconfig`
  求值（`/root/workspace/k90-118/kconfig-out/`）：
  - **仅打补丁、不改 118 `gki_defconfig`**：`CRYPTO_LZ4KD` 未开 →
    默认项 `ZRAM_DEF_COMP_LZ4KD` 不可见 → Kconfig 回退到第一个可见项
    `ZRAM_DEF_COMP_LZO`，结果为 `CONFIG_ZRAM_DEF_COMP_LZO=y`、
    `CONFIG_ZRAM_DEF_COMP="lzo"`、`# CONFIG_ZRAM_SDDC is not set`、
    `# CONFIG_ZRAM_DEF_RECOMP_ZSTD is not set`。
    而 pristine 118 `gki_defconfig` 求值为
    `CONFIG_ZRAM_DEF_COMP_LZORLE=y`、`CONFIG_ZRAM_DEF_COMP="lzo-rle"`。
    **因此仅打补丁而不加配置，默认压缩机会从 lzo-rle 静默变成 lzo，
    必须同时开启 `CONFIG_CRYPTO_LZ4KD=y`（或显式
    `CONFIG_ZRAM_SDDC=y` + `CONFIG_ZRAM_DEF_COMP_LZ4KDS=y`）。**
  - **按 K90 目标配置**（把 `pipeline/config/lz4kd_zram.fragment` 追加到
    已求值的 `.config` 后 `olddefconfig`，等价于 build.yml 的
    “配置 K90 LZ4KDS / ZRAM 选项”步骤）：解析为
    `CONFIG_ZRAM=y`、`CONFIG_ZSMALLOC=y`、`CONFIG_ZRAM_SDDC=y`、
    `CONFIG_ZRAM_DEF_COMP_LZ4KDS=y`、`CONFIG_ZRAM_DEF_COMP="lz4kds"`、
    `CONFIG_ZRAM_MULTI_COMP=y`、`CONFIG_ZRAM_TRACK_ENTRY_ACTIME=y`、
    `CONFIG_ZRAM_WRITEBACK=y`、`CONFIG_ZRAM_DEF_RECOMP_ZSTD=y`、
    `CONFIG_CRYPTO_LZ4KD=y`、`CONFIG_CRYPTO_LZ4HC=y`、
    `CONFIG_CRYPTO_LZ4K` 未设置、`CONFIG_CRYPTO_ZSTD=y`、
    `CONFIG_ZSTD_COMPRESS=y`、`CONFIG_ZSTD_DECOMPRESS=y`，无 unmet
    dependency（仅有 choice override 提示）。
- Kconfig 语义确认：`ZRAM_SDDC` 是 bool 而 `ZRAM` 是 tristate，118 的
  `scripts/kconfig/symbol.c:215` 在依赖为 m 时把 bool 提升为 yes，因此
  `ZRAM=m` 不会阻断 `ZRAM_SDDC=y`（不过 K90 目标配置把 ZRAM 设为 y 编入
  Image）。
- `ZRAM_SDDC_KUNIT_TEST` 依赖 `ZRAM_SDDC && KUNIT=y`；118 `gki_defconfig`
  中 `CONFIG_KUNIT=m`，所以该项无法开启（K90 不需要）。

### 4.2 118 `arch/arm64/configs/gki_defconfig` 配置现状

`gki_defconfig` 原始值 / 仅打补丁后求值 / K90 目标值：

| 配置 | 118 gki_defconfig | 打补丁后求值 | K90 目标（build.yml 配置步骤） |
|---|---|---|---|
| `CONFIG_ZRAM` | `m`（332 行） | `m` | `y` |
| `CONFIG_ZRAM_WRITEBACK` | `y`（333 行） | `y` | `y` |
| `CONFIG_ZRAM_MULTI_COMP` | `y`（334 行） | `y` | `y` |
| `CONFIG_ZRAM_TRACK_ENTRY_ACTIME` | 未出现 | 未设置 | `y`（IDLE 重压缩需要） |
| `CONFIG_ZRAM_MEMORY_TRACKING` | 未出现 | 未设置 | 不需要 |
| `CONFIG_ZSMALLOC` | 未出现（被 ZRAM select） | `m` | `y` |
| `CONFIG_ZRAM_SDDC` | 新符号 | 未设置 | `y` |
| `CONFIG_ZRAM_DEF_COMP_LZ4KD` | 新符号 | 不可见（CRYPTO_LZ4KD=n） | 显式关闭 |
| `CONFIG_ZRAM_DEF_COMP_LZ4KDS` | 新符号 | 未设置（ZRAM_SDDC=n） | `y` |
| `CONFIG_ZRAM_DEF_RECOMP_ZSTD` | 新符号 | 未设置 | `y`（use_zram_zstd 时） |
| `CONFIG_CRYPTO_LZO` | `y`（740 行） | `y` | `y` |
| `CONFIG_CRYPTO_LZ4` | `y`（741 行） | `y` | `y` |
| `CONFIG_CRYPTO_LZ4HC` | 未出现 | 未设置 | `y` |
| `CONFIG_CRYPTO_LZ4K` | 新符号 | 未设置 | 显式关闭 |
| `CONFIG_CRYPTO_LZ4KD` | 新符号 | 未设置 | `y` |
| `CONFIG_CRYPTO_ZSTD` | `y`（742 行） | `y` | `y` |
| `CONFIG_ZSTD_COMPRESS` | 未出现（被 CRYPTO_ZSTD select） | `y` | `y` |
| `CONFIG_ZSTD_DECOMPRESS` | 未出现（被 CRYPTO_ZSTD select） | `y` | `y` |
| `CONFIG_CRYPTO_DEFLATE` | 未出现 | `y`（被其他选项 select） | 不需要 |
| `CONFIG_CRYPTO_842` | 未出现 | 未设置 | 不需要 |
| `CONFIG_IKHEADERS` | `m`（26 行） | `m` | `m`（已有） |
| `CONFIG_KALLSYMS` | 默认 | `y` | `y` |
| `CONFIG_KALLSYMS_ALL` | `y`（49 行） | `y` | `y`（已有） |
| `CONFIG_MODULES` | `y`（99 行）；另 `MODULE_UNLOAD=y`、`MODULE_SIG=y`、`MODULE_SIG_PROTECT=y`、`MODULE_SCMVERSION=y` | 同左 | 同左 |
| `CONFIG_ARM64_4K_PAGES` | 默认（未显式出现） | `y` | `y`（`ZRAM_SDDC` 依赖） |
| `CONFIG_KUNIT` | `m`（787 行） | `m` | 不需要 |

结论/缺口：

- 118 `gki_defconfig` 已有 `ZRAM=m`、`ZRAM_WRITEBACK=y`、
  `ZRAM_MULTI_COMP=y`、`CRYPTO_LZO/LZ4/ZSTD=y`、`IKHEADERS=m`、
  `KALLSYMS_ALL=y`，但**缺少** K90 特性所需的 `ZRAM_TRACK_ENTRY_ACTIME`、
  `ZRAM_SDDC`、`ZRAM_DEF_COMP_LZ4KDS`、`ZRAM_DEF_RECOMP_ZSTD`、
  `CRYPTO_LZ4KD`、`CRYPTO_LZ4HC`，且 `ZRAM`/`ZSMALLOC` 为 `m` 而非编入
  Image 的 `y`。
- 这些缺口由 workflowdev 在 `.github/workflows/build.yml` 的
  “配置 K90 LZ4KDS / ZRAM 选项”步骤（`if: inputs.use_lz4kds`）中补齐，
  且该步骤还会 `disable_cfg CONFIG_ZRAM_DEF_COMP_LZ4KD` 与
  `CONFIG_CRYPTO_LZ4K`；经核对与本补丁栈的 Kconfig 符号一致，解析结果
  如上表（`"lz4kds"` + zstd 二级默认）。`config/k90.fragment` 本身不含
  这些 ZRAM/LZ4KDS 项（属 workflowdev 写范围，本任务未改动）。
- 若后续有构建路径只追加 `config/k90.fragment` 而不执行 build.yml 的
  K90 配置步骤，则必须手工补上 4.1/4.2 的缺失项，否则默认会退化为
  `"lzo"`。

### 4.3 `kernel/module/main.c` blacklist hunk 位置

- 118 补丁 hunk 头：`@@ -2387,13 +2387,26 @@`、`@@ -2402,6 +2415,12 @@`、
  `@@ -2850,10 +2869,6 @@`、`@@ -2914,6 +2929,11 @@`；最终树中
  `custom_module_blacklist[]` 在 2390 行、`custom_blacklist:` 在 2419 行、
  移动后的 `blacklisted(info->name)` 在 2933 行。
- 163 最终树对应位置为 2597 / 2626 / 3140 行，118 整体提前 **207 行**。
  原因与 163 报告一致：163 因 ELF 校验重构（`find_any_unique_sec()` 及
  拆分 `elf_validity_*` helper）在该区域之前增加约 209 行；118 没有该
  重构。两版 `module_blacklist`、`blacklisted()`、`early_mod_check()`、
  `load_module()` 的函数体一致，hunk 正文逐行一致，仅行号不同。
- 118 的 `early_mod_check()` 原本在 `rewrite_section_headers()` 之前做
  blacklist 检查；补丁按 163 的方式将其删除并放到 `load_module()` 中
  `early_mod_check()` 返回之后、`layout_and_allocate()` 之前。`info->name`
  在 `elf_validity_cache_copy()` 中已设置（118 的 1859/1928 行），早于
  `early_mod_check()`；`IS_BUILTIN` 可用（见 3.1）。语义等价。

## 5. lz4kd 源码核对（与 pipeline / SukiSU 原始版本）

- `k90/lz4kd/` 与 `pipeline/third_party/lz4kd/` 执行 `diff -r`：完全一致
  （16 个文件，无 `.git`）。
- `pipeline/third_party/lz4kd` 与 `/tmp/SukiSU_patch/other/zram/lz4k/`：
  `crypto/`、`include/linux/`、各 `Makefile` 完全一致；仅 6 个 lib 源文件
  不同，差异全部是删除了 12 行 `EXPORT_SYMBOL(...)`：
  - `lib/lz4k/lz4k_decode.c`: `EXPORT_SYMBOL(lz4k_decode)`
  - `lib/lz4k/lz4k_encode.c`: `lz4k_encode_state_bytes_min`、`lz4k_encode`、
    `lz4k_version`
  - `lib/lz4kd/lz4kd_decode.c`: `EXPORT_SYMBOL(lz4kd_decode)`
  - `lib/lz4kd/lz4kd_decode_delta.c`: `EXPORT_SYMBOL(lz4kd_decode_delta)`
  - `lib/lz4kd/lz4kd_encode.c`: `lz4kd_encode_state_bytes_min`、`lz4kd_encode`、
    `lz4kd_encoded_bytes_max`、`lz4kd_version`
  - `lib/lz4kd/lz4kd_encode_delta.c`: `lz4kd_encode_state_bytes_min`、
    `lz4kd_encode_delta`
- 整个 `k90/lz4kd/` 内无 `EXPORT_SYMBOL`（不会污染 KMI）。
- SukiSU 的 `lz4kd.patch` 只做接线、不含源码；源码来自
  `other/zram/lz4k/`。`lz4k_oplus` 未纳入、K90 也不启用
  （build.yml 显式关闭 `CONFIG_CRYPTO_LZ4K`，不涉及 lz4k_oplus）。

## 6. 与 163 树的一致性 / 差异汇总

- zram 侧 18 个补丁触及文件（`drivers/block/zram/Kconfig`、`Makefile`、
  `zcomp.c`、`zcomp.h`、`zram_drv.h` 以及 13 个 `sddc/` 新文件）在 118
  应用后与 `work-163/full-work/common` 逐字节一致。
- `lib/Kconfig`、`lib/Makefile`、`crypto/Kconfig`、`crypto/Makefile`、
  `kernel/module/main.c` 因 118↔163 上游差异不与 163 逐字节相同，但三个
  补丁的 `+`/`-` 行集合与 163 完全一致（见 §2）。
- `zram_drv.c` 与 163 的差异仅限 118 原有的上游实现差异：
  1. `writeback_store()`：118 在函数开头用未加锁的 `disksize` 计算
     `nr_pages`，PAGE_WRITEBACK 的 index 检查在 `init_lock` 之前；163 改为
     持锁后计算/检查。
  2. `read_block_state()`：118 在函数开头计算 `nr_pages`、`ts` 在循环外；
     163 改为持锁后计算、`ts` 移入循环。
  3. `bio_endio` 路径：163 用 `goto end_bio`，118 直接 `return`。
  4. 默认压缩算法恢复位置：118 在 `zram_reset_device()`，163 在
     `zram_destroy_comps()`。
  这些均不影响 lz4kd/lz4kds/zstd 的补丁语义；我们的重基已按 118 结构
  适配（见 3.2、3.3）。

## 7. 复现与中间产物（`/root/workspace/k90-118/`）

- `common-118/`：pristine 源码（未修改）。
- `work-118/`：逐补丁 stage 树（git 索引依次为 pristine → lz4kd →
  lz4kds → zstd；未含复制进树的 lz4kd 源码）。
- `verify-118/`：最终验证树（pristine + `k90/lz4kd` 源码 +
  三个交付补丁，零 offset/fuzz）。
- `final-verify-delivered.log`、`verify-118-apply.log`：应用日志。
- `lz4kd-6.6.118.patch`、`0001-zram-lz4kds-6.6.118.patch`、
  `0002-zram-default-recomp-zstd.patch`：与 `k90/patches/` 下交付件同
  sha256 的生成副本。
- `kconfig-pristine/`、`kconfig-out/`、`kconfig-out-frag/`：Kconfig 求值
  输出（pristine / 仅补丁 / 补丁+目标 fragment）。
- 未修改 `k90-build/` 下任何文件；未改 build.yml / workflows /
  config/k90.fragment / k90/anykernel.sh；未 commit/push。
