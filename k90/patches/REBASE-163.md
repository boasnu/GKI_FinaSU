# K90 (annibale) 6.6.163 补丁重基报告

源码基准：`/root/workspace/k90-build/work-163/common`（只读、保持 pristine），
AOSP `android15-6.6-lts` Merge 6.6.163，commit
`9d865c8e0a4043410af4202da662753cd6529c21`（该树为 tarball 解包、无 `.git`，
commit 依据任务说明与 163 pipeline 报告）；`Makefile` VERSION=6、
PATCHLEVEL=6、SUBLEVEL=163；`build.config.common` KMI_GENERATION=8；
`build.config.constants` CLANG_VERSION=r510928。验证副本放在
`/root/workspace/k90-163/`，原树未改动。

重基日期：2026-12-22。写范围：仅 `GKI_FinaSU/k90/patches/` 与
`/root/workspace/k90-163/`；未改 build.yml / workflows / config / docs，
未 commit/push。118 旧文件（`*-6.6.118.patch`、`REBASE-118.md`）原样保留。

## 1. 交付物与 sha256

| 顺序 | 文件（`k90/patches/`） | 作用 | 文件数 / hunk 数 | sha256 |
|---|---|---|---|---|
| 1 | `lz4kd-6.6.163.patch` | crypto/lib/zram 接线 + 内置 zram/zsmalloc/lzo 模块 blacklist | 7 文件 / 11 hunks / 243 行 | `d806dcbb8bc2311c72052b180ecfc571e827a77616b7cea874e2b4dc3b91bc25` |
| 2 | `0001-zram-lz4kds-6.6.163.patch` | LZ4KDS SDDC：13 个新文件 + 6 个修改文件 | 19 文件 / 45 hunks / 6513 行 | `7e31b6e848acf89496c4a18fe4f80bf9d0ed85d99491dfde7cdad2e023f477db` |
| 3 | `0002-zram-default-recomp-zstd-6.6.163.patch` | `CONFIG_ZRAM_DEF_RECOMP_ZSTD` + `default_recompressor` | 2 文件 / 5 hunks / 110 行 | `24799fd4e5c8845d60375abaf8e3f131214a745098c057be3bbafe3168141af3` |

- 第 1、2 个补丁与
  `k90-build/pipeline/patches/{lz4kd/lz4kd-6.6.163.patch,lz4kds/0001-zram-lz4kds-6.6.163.patch}`
  （亦与 `staging-163/patches/` 同名文件）逐字节一致，已验证在 pristine 163 上
  零 offset/fuzz 应用。
- 第 3 个补丁为**重新生成**：旧 pipeline 版
  `pipeline/patches/zram/0002-zram-default-recomp-zstd.patch`
  sha256 `78b611049d1383c039d74a6348f690912e1c2a5132171849e8a66fbf272e52f2`
  （111 行、5 hunks）在 `lz4kd → lz4kds` 之后应用有 offset
  （Kconfig +35、zram_drv +2/+66/+82），已按实际顺序重新生成零 offset 版；
  `+`/`-` 行与旧版完全一致（见 §3.3）。
- `k90/lz4kd/` 源码未改动（16 文件，无 `.git`、无 `EXPORT_SYMBOL`，与
  `pipeline/third_party/lz4kd` 一致）；118 与 163 共用同一份源码，验证时已
  按 build.yml 流程复制进 `verify-163`。
- 118 旧补丁已按 Lead 决定移除（目标版本已切换为 6.6.163）；如需 118 版本可从
  git 历史（commit `bdb2932`）取回。

## 2. 应用顺序与验证结果

应用顺序固定：`lz4kd → lz4kds → zstd`（`0002` 必须在 `0001` 之后；跳过
`lz4kds` 时不能应用 `0002`）。

验证方式：从 pristine `work-163/common` 复制出
`/root/workspace/k90-163/verify-163`，先按 build.yml 的流程把
`k90/lz4kd/` 源码复制到 `crypto/`、`include/linux/`、`lib/lz4k`、
`lib/lz4kd`，再按顺序应用 `k90/patches/` 下三个 163 补丁：

```
patch -p1 --fuzz=0 --batch --forward --no-backup-if-mismatch < <patch>
```

结果（日志：`/root/workspace/k90-163/final-verify-delivered.log`；
旧 zstd 补丁对照日志：`/root/workspace/k90-163/stage-163.log`）：

- 三个补丁均 `rc=0`；输出中无 `offset`、`fuzz`、`FAILED`、`Reversed`；
  无任何 `*.rej` / `*.orig` 残留。
- `verify-163` 与 `work-163`（后者按 `lz4kd → lz4kds → 旧 zstd` 应用并同样
  复制了源码）执行 `diff -rq --exclude=.git`：**TREES IDENTICAL**。
- `lib/lz4kd`（及整个树内复制进去的 lz4kd 源码）无 `EXPORT_SYMBOL`。
- 旧 163 zstd 补丁在 stage2 上确实出现 offset（已作为对照记录）：
  `Kconfig Hunk #1 +35`、`zram_drv.c Hunk #2 +2`、`Hunk #3 +66`、
  `Hunk #4 +82`；新补丁零 offset。

Marker 核对（`verify-163`，行号为最终树）：

- `crypto/Makefile`：164 `obj-$(CONFIG_CRYPTO_LZ4K) += lz4k.o`；
  166 `obj-$(CONFIG_CRYPTO_LZ4KD) += lz4kd.o`
- `lib/Makefile`：204–207 LZ4K/LZ4KD 四项
- `lib/Kconfig`：345/348/351/354 `LZ4K_COMPRESS` / `LZ4K_DECOMPRESS` /
  `LZ4KD_COMPRESS` / `LZ4KD_DECOMPRESS`
- `crypto/Kconfig`：1270 `CRYPTO_LZ4K`，1278 `CRYPTO_LZ4KD`
- `drivers/block/zram/zcomp.c`：33 `"lz4k"`，36 `"lz4kd"`，39 `"deflate"`，
  42 `"lz4kds"`；168/218 为 `lz4kds` 的 delta 能力/特殊分支
- `drivers/block/zram/Kconfig`：18 `config ZRAM_SDDC`，28
  `ZRAM_SDDC_KUNIT_TEST`，30 `depends on ZRAM_SDDC && KUNIT=y`，35
  `default ZRAM_DEF_COMP_LZ4KD`，38 `config ZRAM_DEF_COMP_LZ4KDS`，40
  `depends on ZRAM_SDDC`，85 `default "lz4kds" if ZRAM_DEF_COMP_LZ4KDS`，
  135 `config ZRAM_DEF_RECOMP_ZSTD`
- `drivers/block/zram/zram_drv.c`：45–46 `default_recompressor`；997
  `is_static_comp_algorithm()`；1001–1002 helper 内判断；1011
  `comp_algorithm_set()` 改用 helper；2110 `zram_destroy_comps()` 改用
  helper；2116–2117 `zram_destroy_comps()` 恢复二级默认；2361–2362
  `zram_add()` 注册二级默认
- `kernel/module/main.c`：2597 `custom_module_blacklist[]`；2609
  `blacklisted()`；2626 `custom_blacklist:` 标签及 2627–2628 循环；3140
  `load_module()` 中移动后的 `blacklisted(info->name)` 检查
- `drivers/block/zram/sddc/`：13 个新文件（8 个 `sddc/lz4kd/*` + 5 个
  `zram_sddc*`）；`zram_drv.h` 含 `#include "sddc/zram_sddc.h"` 及
  `sddc` / `sddc_lock` / `sddc_lifecycle_lock` 字段

未做完整内核编译（仅补丁应用 + Kconfig 求值 + 与已构建树/118 对照）。

## 3. 逐补丁说明与旧 163 pipeline 版 / 118 版的差异

### 3.1 `lz4kd-6.6.163.patch`

- 与 pipeline/staging 163 版逐字节相同（sha256 `d806dcbb…`）；7 文件、
  11 hunks、243 行；在 pristine 163 上零 offset/fuzz 应用。
- hunk 位置（163）：`lib/Kconfig` 341、`lib/Makefile` 201、
  `crypto/Kconfig` 1267、`crypto/Makefile` 161、
  `drivers/block/zram/Kconfig` 2 与 17、`drivers/block/zram/zcomp.c` 26、
  `kernel/module/main.c` 2594 / 2609 / 3057 / 3121。
- 与 118 版差异：仅 hunk 行号位置不同——
  `crypto/Kconfig` 1267（118 为 1268；118 在 `authenc` 处多一行
  `select CRYPTO_NULL`）；`kernel/module/main.c` 2594/2609/3057/3121
  （118 为 2387/2402/2850/2914，118 提前 207 行，因 163 的 ELF loader
  校验重构在该区域之前增加约 209 行）；其余 hunk 位置相同。
  `+`/`-` 行完全一致，语义无差异。
- 163 最终树 blacklist 位置：`custom_module_blacklist[]` 2597、
  `blacklisted()` 2609、`custom_blacklist:` 2626、移动后的检查 3140
  （118 为 2390 / 2402 / 2419 / 2933，整体 +207 行）。
  163 中 `info->name` 在 `elf_validity_cache_copy()` 已填充、早于
  `early_mod_check()`；`IS_BUILTIN` 由强制包含的
  `include/linux/kconfig.h` 提供（与 163 pipeline 报告一致）。

### 3.2 `0001-zram-lz4kds-6.6.163.patch`

- 与 pipeline/staging 163 版逐字节相同（sha256 `7e31b6e8…`）；19 文件
  （13 新 + 6 改）、45 hunks、6513 行；在 `163 + lz4kd` 上零 offset/fuzz。
- 唯一与 118 版有语义上下文差异的 hunk：`zram_drv.c` 的
  `zram_reset_device()` 解锁 hunk。163 已把
  `comp_algorithm_set(zram, ZRAM_PRIMARY_COMP, default_compressor);`
  移入 `zram_destroy_comps()`，`zram_reset_device()` 中 `reset_bdev(zram);`
  之后直接是 `up_write(&zram->init_lock);`，所以 163 版 hunk 为：

  ```diff
  @@ -2051,6 +2119,7 @@ static void zram_reset_device(struct zram *zram)
   	memset(&zram->stats, 0, sizeof(zram->stats));
   	reset_bdev(zram);
   	up_write(&zram->init_lock);
  +	mutex_unlock(&zram->sddc_lifecycle_lock);
   }
  ```

  118 版因为 `zram_reset_device()` 仍含 `comp_algorithm_set(...)` 行，hunk
  为 `@@ -2041,6 +2109,7 @@` 且上下文多该行。两版 `+`/`-` 行一致。
- `zram_drv.c` 其余 hunk 行号在 163 与 118 间整体偏移（163 含上游对
  `writeback_store()`/`read_block_state()`/`bio_endio` 的修改，118 没有）；
  163 的 `zram_drv.c` hunk 头依次为 `@@ -139,7 +139,8 @@`、
  `@@ -703,7 +704,8 @@`、`@@ -1241,6 +1243,47 @@`、`@@ -1250,9 +1293,13 @@`、
  `@@ -1288,6 +1335,7 @@`、`@@ -1305,6 +1353,9 @@`、
  `@@ -1322,8 +1373,10 @@`、`@@ -1391,11 +1444,21 @@`、
  `@@ -1451,6 +1514,7 @@`、`@@ -1560,10 +1624,11 @@`、
  `@@ -1848,7 +1913,8 @@`、`@@ -2037,6 +2103,8 @@`、
  `@@ -2051,6 +2119,7 @@`、`@@ -2066,6 +2135,7 @@`、
  `@@ -2094,9 +2164,15 @@`、`@@ -2105,6 +2181,7 @@`、
  `@@ -2209,6 +2286,9 @@`、`@@ -2237,6 +2317,8 @@`（及 `zram_drv.h` 两个）。
- 其余 18 个文件应用后与 163 版结果一致；`+`/`-` 行与 118 版完全一致。

### 3.3 `0002-zram-default-recomp-zstd-6.6.163.patch`

- 重新生成自旧 pipeline 163 版（sha256 `78b61104…`，111 行、5 hunks）。
  旧版在 `163 + lz4kd + lz4kds` 上应用时 offset：`Kconfig +35`、
  `zram_drv.c +2 / +66 / +82`（见 `stage-163.log`）。原因：旧版是针对
  pristine 163 生成的——pristine `drivers/block/zram/Kconfig` 为 98 行，
  而 `lz4kd`（+15 行）与 `lz4kds`（+20 行）后为 133 行，故 zstd 追加块
  从第 96 行移到第 131 行（+35）；`zram_drv.c` 同理在 lz4kds 之后
  第 989/2027/2259 行分别后移 2/66/82 行。
- 新补丁在 `work-163` 中按 `lz4kd → lz4kds` 应用后用 `git diff` 针对
  实际树生成，hunk 头为：
  - `Kconfig`：`@@ -131,3 +131,13 @@ config ZRAM_MULTI_COMP`
  - `zram_drv.c`：`@@ -42,6 +42,9 @@`、`@@ -991,10 +994,21 @@`、
    `@@ -2093,12 +2107,15 @@`、`@@ -2341,6 +2358,9 @@`
  在 `163 + lz4kd + lz4kds` 上零 offset；2 文件、5 hunks、110 行。
  `+`/`-` 行与旧 pipeline 163 版逐行一致（仅 hunk 位置/行数变化；少 1 行
  是邮件头去掉了旧版的伪 `From <sha>` 行，diff 正文相同）。
- 与 118 版差异：
  - 118 版为 6 hunks（113 行，sha256 `03d682a6…`），163 版为 5 hunks
    （1 Kconfig + 4 zram_drv）。118 的二级默认恢复在
    `zram_reset_device()`（独立 hunk）；163 的二级默认恢复在
    `zram_destroy_comps()`（与 kfree 判断同一 hunk），`zram_add()` 相同。
  - 语义差异：163 的 `zram_destroy_comps()` 同时恢复主/二级默认，
    `disksize_store()` 失败路径也会恢复；118 的 `zram_destroy_comps()`
    不恢复，失败路径主/二级都不恢复（118 上游既有行为，见 REBASE-118）。
  - 更正：`REBASE-118.md` 中写“163 版为 4 hunks”有误，旧 163 pipeline 版
    实际为 **5 hunks**（1 Kconfig + 4 zram_drv）；118 为 6 hunks（多出 1 个
    `zram_reset_device` hunk）。本 163 版同样为 5 hunks。118 旧文件按
    Lead 要求未改动。

## 4. 163 `arch/arm64/configs/gki_defconfig` 现状 / 缺口

`gki_defconfig` 原始值 / 仅打补丁后求值 / K90 目标值：

| 配置 | 163 gki_defconfig | 打补丁后求值（stock defconfig） | K90 目标（build.yml 配置步骤） |
|---|---|---|---|
| `CONFIG_ZRAM` | `m`（331 行） | `m` | `y` |
| `CONFIG_ZRAM_WRITEBACK` | `y`（332 行） | `y` | `y` |
| `CONFIG_ZRAM_MULTI_COMP` | `y`（333 行） | `y` | `y` |
| `CONFIG_ZRAM_TRACK_ENTRY_ACTIME` | 未出现 | 未设置 | `y`（IDLE 重压缩需要） |
| `CONFIG_ZRAM_MEMORY_TRACKING` | 未出现 | 未设置 | 不需要 |
| `CONFIG_ZSMALLOC` | 未出现（被 ZRAM select） | `m` | `y` |
| `CONFIG_ZRAM_SDDC` | 新符号 | 未设置 | `y` |
| `CONFIG_ZRAM_DEF_COMP_LZ4KD` | 新符号 | 不可见（CRYPTO_LZ4KD=n） | 显式关闭 |
| `CONFIG_ZRAM_DEF_COMP_LZ4KDS` | 新符号 | 未设置（ZRAM_SDDC=n） | `y` |
| `CONFIG_ZRAM_DEF_RECOMP_ZSTD` | 新符号 | 未设置 | `y`（use_zram_zstd 时） |
| `CONFIG_CRYPTO_LZO` | `y`（742 行） | `y` | `y` |
| `CONFIG_CRYPTO_LZ4` | `y`（743 行） | `y` | `y` |
| `CONFIG_CRYPTO_LZ4HC` | 未出现 | 未设置 | `y` |
| `CONFIG_CRYPTO_LZ4K` | 新符号 | 未设置 | 显式关闭 |
| `CONFIG_CRYPTO_LZ4KD` | 新符号 | 未设置 | `y` |
| `CONFIG_CRYPTO_ZSTD` | `y`（744 行） | `y` | `y` |
| `CONFIG_ZSTD_COMPRESS` | 未出现（被 CRYPTO_ZSTD select） | `y` | `y` |
| `CONFIG_ZSTD_DECOMPRESS` | 未出现（被 CRYPTO_ZSTD select） | `y` | `y` |
| `CONFIG_CRYPTO_DEFLATE` | 未出现 | `y`（被其他选项 select） | 不需要 |
| `CONFIG_CRYPTO_842` | 未出现 | 未设置 | 不需要 |
| `CONFIG_IKHEADERS` | `m`（26 行） | `m` | `m`（已有） |
| `CONFIG_KALLSYMS` | 默认 | `y` | `y` |
| `CONFIG_KALLSYMS_ALL` | `y`（49 行） | `y` | `y`（已有） |
| `CONFIG_MODULES` | `y`（99 行）；另 `MODULE_UNLOAD=y`、`MODULE_SIG=y`、`MODULE_SIG_PROTECT=y`、`MODULE_SCMVERSION=y` | 同左 | 同左 |
| `CONFIG_ARM64_4K_PAGES` | 默认（未显式出现） | `y` | `y`（`ZRAM_SDDC` 依赖） |
| `CONFIG_KUNIT` | `m`（789 行） | `m` | 不需要 |

Kconfig 求值（宿主 gcc，out-of-tree，输出在
`/root/workspace/k90-163/{kconfig-pristine,kconfig-out,kconfig-out-frag}`）：

- pristine 163 `gki_defconfig`：`CONFIG_ZRAM_DEF_COMP_LZORLE=y`、
  `CONFIG_ZRAM_DEF_COMP="lzo-rle"`。
- 仅打补丁、不改 `gki_defconfig`：choice 显式默认
  `default ZRAM_DEF_COMP_LZ4KD` 因 `CRYPTO_LZ4KD` 未开而不可见，回退到
  第一个可见项 `ZRAM_DEF_COMP_LZO`，结果 `CONFIG_ZRAM_DEF_COMP="lzo"`、
  `# CONFIG_ZRAM_SDDC is not set`、`# CONFIG_ZRAM_DEF_RECOMP_ZSTD is not set`。
  **仅打补丁不配置会把默认压缩机从 `lzo-rle` 静默改成 `lzo`；必须开启
  `CONFIG_CRYPTO_LZ4KD=y` 或显式
  `CONFIG_ZRAM_SDDC=y` + `CONFIG_ZRAM_DEF_COMP_LZ4KDS=y`。**
- 补丁 + K90 fragment（`pipeline/config/lz4kd_zram.fragment` 追加到求值后
  的 `.config` 再 `olddefconfig`，与 build.yml 的“配置 K90 LZ4KDS /
  ZRAM 选项”步骤等价）：解析为 `CONFIG_ZRAM=y`、`CONFIG_ZSMALLOC=y`、
  `CONFIG_ZRAM_SDDC=y`、`CONFIG_ZRAM_DEF_COMP_LZ4KDS=y`、
  `CONFIG_ZRAM_DEF_COMP="lz4kds"`、`CONFIG_ZRAM_MULTI_COMP=y`、
  `CONFIG_ZRAM_TRACK_ENTRY_ACTIME=y`、`CONFIG_ZRAM_WRITEBACK=y`、
  `CONFIG_ZRAM_DEF_RECOMP_ZSTD=y`、`CONFIG_CRYPTO_LZ4KD=y`、
  `CONFIG_CRYPTO_LZ4HC=y`、`CONFIG_CRYPTO_LZ4K` 未设置、
  `CONFIG_CRYPTO_ZSTD=y`、`CONFIG_ZSTD_COMPRESS=y`、
  `CONFIG_ZSTD_DECOMPRESS=y`。
- 163 `gki_defconfig` 与 118 的差异均在 ZRAM/crypto 块之外（如移除
  `MEMFD_ASHMEM_SHIM`/`TLS`/`SECURITYFS`，新增 `CONNECTOR`/`NINTENDO_FF`/
  `USB_XHCI_PCI_RENESAS`/`ANDROID_WRAPFD`/`SECURITY_SAFESETID` 等）；ZRAM
  块内容相同但行号前移 1 行（331–333 vs 118 的 332–334），crypto 块内容
  相同但行号后移 2 行（742–744 vs 740–742）。
- 缺口与 118 相同：163 `gki_defconfig` 缺 `ZRAM_TRACK_ENTRY_ACTIME`、
  `ZRAM_SDDC`、`ZRAM_DEF_COMP_LZ4KDS`、`ZRAM_DEF_RECOMP_ZSTD`、
  `CRYPTO_LZ4KD`、`CRYPTO_LZ4HC`，且 `ZRAM`/`ZSMALLOC` 为 `m`。
  `config/k90.fragment` 本身不含这些项；由 build.yml 的 K90 配置步骤补齐
  （已只读核对；本任务未改 workflow/config）。
- `ZRAM_SDDC_KUNIT_TEST` 依赖 `ZRAM_SDDC && KUNIT=y`；163 `gki_defconfig`
  中 `CONFIG_KUNIT=m`，故不可开启（K90 不需要）。

## 5. `kernel/module/main.c` blacklist 位置（163）

- 163 补丁 hunk 头：`@@ -2594,13 +2594,26 @@`、`@@ -2609,6 +2622,12 @@`、
  `@@ -3057,10 +3076,6 @@`、`@@ -3121,6 +3136,11 @@`；最终树 markers：
  `custom_module_blacklist[]` 2597、`blacklisted()` 2609、
  `custom_blacklist:` 2626、移动后的检查 3140。
- 118 对应 2390 / 2402 / 2419 / 2933，163 整体后移 207 行（163 的 ELF
  校验重构；与 pipeline 报告的 +209 量级一致）。hunk 正文/上下文与 118
  完全一致，语义等价。

## 6. 与 workflow 的对接（只读核对，未修改）

- `.github/workflows/build.yml` 的“应用 K90 LZ4KDS 补丁栈”步骤当前已引用
  163 文件名：`lz4kd-6.6.163.patch`、`0001-zram-lz4kds-6.6.163.patch`、
  `0002-zram-default-recomp-zstd-6.6.163.patch`（1426–1428 行），复制源码
  路径与 `patch -p1 --fuzz=0 --batch --forward --no-backup-if-mismatch`
  参数与本次验证一致；其 marker 检查（`crypto/Makefile`、`zcomp.c`、
  zram Kconfig、`kernel/module/main.c`、`zram_drv.h`、`sddc/*.c`、
  `default_recompressor` 等）在 `verify-163` 上全部满足。
- K90 配置步骤仍会补齐 §4 所列配置项并关闭 `CONFIG_ZRAM_DEF_COMP_LZ4KD`
  与 `CONFIG_CRYPTO_LZ4K`。

## 7. 复现与中间产物（`/root/workspace/k90-163/`）

- `work-163/`：pristine 副本 + git 索引（pristine → lz4kd → lz4kds →
  旧 zstd，后复制源码）；用于生成 zstd 精确 diff。
- `verify-163/`：最终验证树（pristine + `k90/lz4kd` 源码 + 三个交付补丁，
  零 offset/fuzz）。
- `stage-163.log`：旧 163 pipeline zstd 补丁的 offset 对照日志。
- `final-verify-delivered.log`：使用 `GKI_FinaSU/k90/patches/` 交付件
  的应用日志。
- `0002-zram-default-recomp-zstd-6.6.163.patch`：与 `k90/patches/` 交付件
  同 sha256 的生成副本；`zstd-163.diff`：对应的纯 git diff。
- `kconfig-pristine/`、`kconfig-out/`、`kconfig-out-frag/`：Kconfig 求值
  输出（pristine 163 / 仅补丁 / 补丁+K90 fragment）。
- 原树 `/root/workspace/k90-build/work-163/common` 未改动（确认无
  `.config`、无 `lz4kd`/`sddc` 新增文件）。
- 118 旧补丁与 `REBASE-118.md` 原样保留；未 commit/push。
