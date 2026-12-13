#include <linux/module.h>
#include <linux/kernel.h>
#include <linux/blkdev.h>
#include <linux/bio.h>
#include <linux/highmem.h>

#define DEV_SIZE (1024 * 1024 * 10)
static struct gendisk *disk;
static int major;

static void dzi_submit_bio(struct bio *bio)
{
    struct bio_vec bvec;
    struct bvec_iter bio_iter;
    if (bio_op(bio) == REQ_OP_READ) {
        bio_for_each_segment(bvec, bio, bio_iter) {
            char *p = kmap_atomic(bvec.bv_page);
            memset(p + bvec.bv_offset, 0, bvec.bv_len);
            kunmap_atomic(p);
        }
    }
    bio_endio(bio);
}

static const struct block_device_operations dzi_fops = {
    .owner = THIS_MODULE,
    .submit_bio = dzi_submit_bio,
};

static int __init dzi_init(void)
{
    struct queue_limits lim = {
        .logical_block_size = 512
    };
    major = register_blkdev(0, "dzimit");
    if (major < 0)
        return major;
    disk = blk_alloc_disk(&lim, NUMA_NO_NODE);
    if (IS_ERR(disk)) {
        unregister_blkdev(major, "dzimit");
        return PTR_ERR(disk);
    }

    disk->major = major;
    disk->minors = 1;
    disk->first_minor = 0;
    disk->fops = &dzi_fops;
    disk->flags |= GENHD_FL_NO_PART;
    strcpy(disk->disk_name, "dzimit");

    set_capacity(disk, DEV_SIZE / 512);
    int e = add_disk(disk);
    if (e) {
        put_disk(disk);
        unregister_blkdev(major, "dzimit");
        return e;
    }

    printk(KERN_INFO "loaded dzimit, major=%d\n", major);
    return 0;
}

static void __exit dzi_exit(void)
{
    del_gendisk(disk);
    put_disk(disk);
    unregister_blkdev(major, "dzimit");
    printk(KERN_INFO "unloaded dzimit\n");
}

module_init(dzi_init);
module_exit(dzi_exit);

MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("/dev/zero imitator");
