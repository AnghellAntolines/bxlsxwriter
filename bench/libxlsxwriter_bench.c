// Benchmark de generación XLSX con libxlsxwriter original (C) frente a bxlsxwriter (Blood).
// Compilación: ver `bench/build_bench.sh`.
// Uso: libxlsxwriter_bench <salida.xlsx> [filas=5000] [cols=10] [constant_memory=0] [modo=strings|numbers|formulas|styles|mixed]

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <time.h>
#include <sys/stat.h>
#include "xlsxwriter.h"

static uint64_t now_ns(void) {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (uint64_t)ts.tv_sec * 1000000000ULL + (uint64_t)ts.tv_nsec;
}

static uint64_t file_size(const char *path) {
    struct stat st;
    if (stat(path, &st) != 0) return 0;
    return (uint64_t)st.st_size;
}

int main(int argc, char **argv) {
    const char *out_path = argc > 1 ? argv[1] : "/tmp/out_libxlsxwriter.xlsx";
    uint32_t rows = argc > 2 ? (uint32_t)atoi(argv[2]) : 5000;
    uint16_t cols = argc > 3 ? (uint16_t)atoi(argv[3]) : 10;
    int constant_memory = argc > 4 ? atoi(argv[4]) : 0;
    const char *mode = argc > 5 ? argv[5] : "mixed";

    uint64_t t0 = now_ns();

    lxw_workbook_options opts = { .constant_memory = (uint8_t)(constant_memory ? 1 : 0), .tmpdir = NULL, .use_zip64 = 0, .output_buffer = NULL, .output_buffer_size = NULL };
    lxw_workbook *wb = workbook_new_opt(out_path, &opts);
    if (!wb) {
        fprintf(stderr, "workbook_new_opt failed\n");
        return 1;
    }
    lxw_worksheet *ws = workbook_add_worksheet(wb, "Datos");
    if (!ws) {
        workbook_close(wb);
        fprintf(stderr, "workbook_add_worksheet failed\n");
        return 1;
    }

    lxw_format *hdr_fmt = workbook_add_format(wb);
    format_set_bold(hdr_fmt);
    format_set_bg_color(hdr_fmt, 0x1F4E78);
    format_set_font_color(hdr_fmt, LXW_COLOR_WHITE);

    lxw_format *num_fmt = workbook_add_format(wb);
    format_set_num_format(num_fmt, "#,##0.00");

    lxw_format *bold_fmt = workbook_add_format(wb);
    format_set_bold(bold_fmt);
    lxw_format *italic_fmt = workbook_add_format(wb);
    format_set_italic(italic_fmt);

    if (strcmp(mode, "images") == 0) {
        uint32_t n = rows / 50;
        for (uint32_t i = 0; i < n; i++) {
            const char *path = (i % 2 == 0) ? "examples/assets/logo.png"
                                            : "examples/assets/logo_small.png";
            worksheet_insert_image(ws, i * 10, 0, path);
        }
    } else if (strcmp(mode, "comments") == 0) {
        for (uint32_t r = 0; r < rows; r++) {
            worksheet_write_comment(ws, r, 0, "Comentario de prueba");
        }
    } else if (strcmp(mode, "urls") == 0) {
        for (uint32_t r = 0; r < rows; r++) {
            char url[128];
            snprintf(url, sizeof(url), "https://example.com/hoja/%u", (unsigned)r);
            worksheet_write_url(ws, r, 0, url, NULL);
        }
    } else if (strcmp(mode, "rich") == 0) {
        lxw_rich_string_tuple f1 = {.format = NULL,       .string = "Este es "};
        lxw_rich_string_tuple f2 = {.format = bold_fmt,   .string = "negrita"};
        lxw_rich_string_tuple f3 = {.format = NULL,       .string = " y "};
        lxw_rich_string_tuple f4 = {.format = italic_fmt, .string = "cursiva"};
        lxw_rich_string_tuple *rs[] = {&f1, &f2, &f3, &f4, NULL};
        for (uint32_t r = 0; r < rows; r++) {
            worksheet_write_rich_string(ws, r, 0, rs, NULL);
        }
    } else if (strcmp(mode, "conditional") == 0) {
        lxw_conditional_format cf = {0};
        cf.type = LXW_CONDITIONAL_TYPE_CELL;
        cf.criteria = LXW_CONDITIONAL_CRITERIA_GREATER_THAN;
        cf.value = (double)(rows / 2);
        cf.format = num_fmt;
        for (uint32_t r = 0; r < rows; r++) {
            worksheet_write_number(ws, r, 0, (double)r, NULL);
            worksheet_conditional_format_range(ws, r, 0, r, 0, &cf);
        }
    } else if (strcmp(mode, "validation") == 0) {
        lxw_data_validation dv = {0};
        dv.validate = LXW_VALIDATION_TYPE_INTEGER;
        dv.criteria = LXW_VALIDATION_CRITERIA_BETWEEN;
        dv.minimum_number = 1;
        dv.maximum_number = 10;
        for (uint32_t r = 0; r < rows; r++) {
            worksheet_write_number(ws, r, 0, (double)r, NULL);
            worksheet_data_validation_range(ws, r, 0, r, 0, &dv);
        }
    } else if (strcmp(mode, "tables") == 0) {
        uint32_t n_tables = rows / 500;
        for (uint32_t t = 0; t < n_tables; t++) {
            uint32_t first_row = t * 60;
            uint32_t last_row = first_row + 50;
            worksheet_add_table(ws, first_row, 0, last_row, 4, NULL);
            for (uint32_t rr = 0; rr < 50; rr++) {
                for (uint16_t cc = 0; cc < 5; cc++) {
                    double val = (double)((t + 1) * (rr + 1) * (cc + 1));
                    worksheet_write_number(ws, first_row + 1 + rr, cc, val, NULL);
                }
            }
        }
    } else if (strcmp(mode, "charts") == 0) {
        for (uint32_t r = 0; r < 100; r++) {
            worksheet_write_number(ws, r, 0, (double)r, NULL);
            worksheet_write_number(ws, r, 1, (double)(r * r), NULL);
        }
        uint32_t n_charts = rows / 100;
        for (uint32_t i = 0; i < n_charts; i++) {
            char title[64];
            snprintf(title, sizeof(title), "Gr\303\241fico %u", (unsigned)(i + 1));
            lxw_chart *chart = workbook_add_chart(wb, LXW_CHART_COLUMN);
            chart_title_set_name(chart, title);
            chart_add_series(chart, "=Datos!$A$1:$A$100", "=Datos!$B$1:$B$100");
            worksheet_insert_chart(ws, i * 20, 4, chart);
        }
    } else {
        for (uint16_t c = 0; c < cols; c++) {
            char hdr[32];
            snprintf(hdr, sizeof(hdr), "Col_%u", (unsigned)(c + 1));
            worksheet_write_string(ws, 0, c, hdr, hdr_fmt);
        }

        for (uint32_t r = 1; r <= rows; r++) {
            for (uint16_t c = 0; c < cols; c++) {
                if (strcmp(mode, "strings") == 0) {
                    char buf[64];
                    snprintf(buf, sizeof(buf), "Fila %u Col %u texto de prueba", (unsigned)r, (unsigned)c);
                    worksheet_write_string(ws, r, c, buf, NULL);
                } else if (strcmp(mode, "numbers") == 0) {
                    worksheet_write_number(ws, r, c, (double)r * 1.25 + (double)c, NULL);
                } else if (strcmp(mode, "formulas") == 0) {
                    if (c == cols - 1 && cols >= 2) {
                        worksheet_write_formula(ws, r, c, "=SUM(A2:B2)", NULL);
                    } else {
                        worksheet_write_number(ws, r, c, (double)(r + c), NULL);
                    }
                } else if (strcmp(mode, "styles") == 0) {
                    worksheet_write_number(ws, r, c, (double)r * 3.14159, num_fmt);
                } else {
                    if ((c % 3) == 0) {
                        char buf[64];
                        snprintf(buf, sizeof(buf), "Item-%u-%u", (unsigned)r, (unsigned)c);
                        worksheet_write_string(ws, r, c, buf, NULL);
                    } else if ((c % 3) == 1) {
                        worksheet_write_number(ws, r, c, (double)r * 10.5 + (double)c, num_fmt);
                    } else {
                        worksheet_write_number(ws, r, c, (double)(r * (c + 1)), NULL);
                    }
                }
            }
        }
    }

    lxw_error err = workbook_close(wb);
    if (err != LXW_NO_ERROR) {
        fprintf(stderr, "workbook_close error: %d (%s)\n", (int)err, lxw_strerror(err));
        return 1;
    }

    uint64_t t1 = now_ns();
    uint64_t total_us = (t1 - t0) / 1000ULL;
    uint64_t bytes = file_size(out_path);
    printf("total_us=%llu bytes=%llu\n", (unsigned long long)total_us, (unsigned long long)bytes);
    return 0;
}
