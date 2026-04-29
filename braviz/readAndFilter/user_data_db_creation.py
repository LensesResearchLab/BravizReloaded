##############################################################################
#    Braviz, Brain Data interactive visualization                            #
#    Copyright (C) 2014  Diego Angulo                                        #
#                                                                            #
#    This program is free software: you can redistribute it and/or modify    #
#    it under the terms of the GNU Lesser General Public License as          #
#    published by  the Free Software Foundation, either version 3 of the     #
#    License, or (at your option) any later version.                         #
#                                                                            #
#    This program is distributed in the hope that it will be useful,         #
#    but WITHOUT ANY WARRANTY; without even the implied warranty of          #
#    MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the           #
#    GNU Lesser General Public License for more details.                     #
#                                                                            #
#    You should have received a copy of the GNU Lesser General Public License#
#    along with this program.  If not, see <http://www.gnu.org/licenses/>.   #
##############################################################################


import pickle
import sys

from braviz.readAndFilter.tabular_data import get_connection

__author__ = 'Diego'

if __name__ == "__main__":
    print("This file is not meant to be executed")
    sys.exit(0)


def create_tables(conn=None):
    if conn is None:
        conn = get_connection()

    # applications table
    q = """CREATE TABLE IF NOT EXISTS applications (
    app_idx INTEGER PRIMARY KEY,
    exec_name TEXT
    );"""

    conn.execute(q)
    conn.commit()

    # scenarios table
    q = """CREATE TABLE IF NOT EXISTS scenarios (
    scn_id INTEGER PRIMARY KEY,
    app_idx INTEGER REFERENCES applications(app_idx),
    scn_name TEXT,
    scn_date  DATETIME DEFAULT CURRENT_TIMESTAMP,
    scn_desc TEXT,
    scn_data BLOB
    );
    """

    conn.execute(q)
    conn.commit()

    # variables and scenarios table
    q = """
    CREATE TABLE IF NOT EXISTS vars_scenarios (
    var_idx INTEGER REFERENCES variables(var_idx),
    scn_id INTEGER REFERENCES scenarios(scn_id)
    );
    """

    conn.execute(q)
    conn.commit()

    q = """
    CREATE TABLE IF NOT EXISTS subj_samples (
    sample_idx INTEGER PRIMARY KEY,
    sample_name TEXT,
    sample_desc TEXT,
    sample_data BLOB,
    sample_size INTEGER
    );
    """

    conn.execute(q)
    conn.commit()

    q = """
    CREATE TABLE IF NOT EXISTS subj_comments (
    subject INTEGER PRIMARY KEY,
    comment TEXT
    );
    """

    conn.execute(q)
    conn.commit()


def _applications_column_names(conn):
    cur = conn.execute("PRAGMA table_info(applications)")
    return {row[1] for row in cur.fetchall()}


def _subj_samples_column_names(conn):
    cur = conn.execute("PRAGMA table_info(subj_samples)")
    return {row[1] for row in cur.fetchall()}


def ensure_subj_samples_table_schema(conn):
    """
    SQLite deja intacta una tabla ``subj_samples`` ya existente al hacer
    ``CREATE TABLE IF NOT EXISTS``. Bases antiguas pueden no tener ``sample_size``.
    """
    cur = conn.execute(
        "SELECT count(*) FROM sqlite_master WHERE type='table' AND name='subj_samples'"
    )
    if cur.fetchone()[0] == 0:
        return
    cols = _subj_samples_column_names(conn)
    if "sample_size" in cols:
        return
    conn.execute("ALTER TABLE subj_samples ADD COLUMN sample_size INTEGER")
    conn.commit()
    cur = conn.execute("SELECT sample_idx, sample_data FROM subj_samples")
    for sample_idx, blob in cur.fetchall():
        if blob is None:
            n = 0
        else:
            try:
                data = pickle.loads(blob)
            except Exception:
                try:
                    data = pickle.loads(str(blob))
                except Exception:
                    n = 0
                else:
                    n = len(data)
            else:
                n = len(data)
        conn.execute(
            "UPDATE subj_samples SET sample_size = ? WHERE sample_idx = ?",
            (n, sample_idx),
        )
    conn.commit()


def ensure_applications_table_schema(conn):
    """
    SQLite leaves an existing ``applications`` table unchanged on
    ``CREATE TABLE IF NOT EXISTS``. Older Braviz DBs may lack ``exec_name``.
    """
    cur = conn.execute(
        "SELECT count(*) FROM sqlite_master WHERE type='table' AND name='applications'"
    )
    if cur.fetchone()[0] == 0:
        return
    cols = _applications_column_names(conn)
    if "exec_name" not in cols:
        conn.execute("ALTER TABLE applications ADD COLUMN exec_name TEXT")
        conn.commit()


_applications_dir = {
    1: "subject_overview",
    2: "anova_task",
    3: "sample_overview",
    4: "lm_task",
    5: "logic_bundles",
    6: "build_roi",
    7: "fmri_explorer",
    8: "measure_task",
    9: "correlations",
    10: "braviz_menu2",
    11: "braviz_web_server",
}


def update_current_applications(conn=None):
    applications = _applications_dir
    if conn is None:
        conn = get_connection()
    ensure_applications_table_schema(conn)
    ensure_subj_samples_table_schema(conn)
    q = "SELECT app_idx, exec_name FROM applications ORDER BY app_idx"
    cur = conn.execute(q)
    db_tuples = cur.fetchall()
    db_dict = dict(db_tuples)
    add_q = "INSERT INTO applications (app_idx, exec_name) VALUES (?,?)"
    update_q = "UPDATE OR ABORT applications SET exec_name = ? WHERE app_idx = ?"
    with conn:
        for k, v in applications.items():
            if k not in db_dict:
                conn.execute(add_q, (k, v))
            else:
                v2 = db_dict[k]
                if v2 is None or str(v) != str(v2):
                    conn.execute(update_q, (v, k))
